"""三個模型：同區同型態中位數、特徵價格迴歸、LightGBM。

每個模型都有 fit(train) 與 predict(table)，predict 回傳每坪單價（萬元）。
時間的處理方式一致：只知道訓練期的價格水準，訓練期之後都用訓練期最後幾季的水準預測。
"""

import lightgbm as lgb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from pipeline import config

ADDITIONS = [
    "has_balcony_addition",
    "has_mezzanine",
    "has_rooftop_addition",
    "has_other_addition",
    "has_unspecified_addition",
]
FLAGS = ["is_ground_floor", "has_management", "has_parking", *ADDITIONS]

TREE_FEATURES = [
    "district",
    "lon",
    "lat",
    "mrt_distance",
    "home_type",
    "has_elevator",
    "age_years",
    "floor",
    "total_floors",
    "area_ping",
    "rooms",
    "living_rooms",
    "bathrooms",
    *FLAGS,
]

OLS_FORMULA = " + ".join(
    [
        "log_price ~ 0 + C(sale_quarter)",
        "C(district, Treatment('大安區'))",
        "C(home_type, Treatment('公寓'))",
        "age_years + I(age_years ** 2)",
        "log_area",
        "floor + total_floors",
        "log_mrt",
        "rooms + living_rooms + bathrooms",
        *FLAGS,
    ]
)


class MedianRule:
    """同行政區、同型態在訓練期最後四季的單價中位數，筆數太少就用全市同型態。"""

    def fit(self, train: pd.DataFrame) -> "MedianRule":
        quarters = sorted(train["sale_quarter"].unique())[-config.RULE_QUARTERS :]
        recent = train[train["sale_quarter"].isin(quarters)]
        groups = recent.groupby(["district", "home_type"])["unit_price"].agg(["median", "size"])
        self.by_district = groups.loc[groups["size"] >= config.RULE_MIN_SALES, "median"]
        self.by_type = recent.groupby("home_type")["unit_price"].median()
        return self

    def predict(self, table: pd.DataFrame) -> pd.Series:
        keys = ["district", "home_type"]
        price = table[keys].join(self.by_district.rename("price"), on=keys)["price"]
        return price.fillna(table["home_type"].map(self.by_type))


class HedonicModel:
    """log(單價) 的特徵價格迴歸。季別固定效果就是控制房屋條件後的房價指數。"""

    def __init__(self, base_quarters: int = config.INDEX_BASE_QUARTERS) -> None:
        self.base_quarters = base_quarters

    def _prepare(self, table: pd.DataFrame) -> pd.DataFrame:
        filled = table["total_floors"].astype("float64")
        filled = filled.fillna(table["home_type"].map(self.typical_floors))
        flags = {name: table[name].astype(float) for name in FLAGS}
        return table.assign(
            total_floors=filled,
            log_area=np.log(table["area_ping"]),
            log_mrt=np.log(table["mrt_distance"].clip(lower=50)),
            **flags,
        )

    def fit(self, train: pd.DataFrame) -> "HedonicModel":
        self.typical_floors = train.groupby("home_type")["total_floors"].median().astype(float)
        data = self._prepare(train).assign(log_price=np.log(train["unit_price"]))
        # 同一棟的成交互相影響，標準誤依門牌（到號）群聚
        groups = pd.factorize(train["building"])[0]
        self.result = smf.ols(OLS_FORMULA, data).fit(
            cov_type="cluster", cov_kwds={"groups": groups}
        )
        quarter = self.result.params.filter(like="C(sale_quarter)")
        quarter.index = quarter.index.str.extract(r"\[(.+)\]")[0]
        self.index = quarter.sort_index()
        self.base_level = self.index.iloc[-self.base_quarters :].mean()
        self.last_quarter = self.index.index[-1]
        return self

    def level(self, quarter: pd.Series) -> pd.Series:
        """各季的 log 價格水準。訓練期之後一律用訓練期最後幾季的平均。"""
        return quarter.map(self.index).astype(float).fillna(self.base_level)

    def predict_log(self, table: pd.DataFrame) -> pd.Series:
        # 沒看過的季別沒有係數，先借用最後一季計算，再換成基準水準
        data = self._prepare(table).assign(sale_quarter=self.last_quarter)
        same_level = self.result.predict(data) - self.index[self.last_quarter]
        return same_level + self.level(table["sale_quarter"])

    def predict(self, table: pd.DataFrame) -> pd.Series:
        return np.exp(self.predict_log(table))


class TreeModel:
    """LightGBM。先扣掉迴歸估出的價格水準，樹只學房屋條件與位置的差異。"""

    def __init__(
        self,
        hedonic: HedonicModel,
        params: dict,
        rounds: int = config.TREE_MAX_ROUNDS,
        columns: list[str] = TREE_FEATURES,
    ) -> None:
        self.hedonic = hedonic
        self.columns = columns
        self.params = {
            "objective": "regression",
            "verbosity": -1,
            "seed": config.MODEL_SEED,
            "deterministic": True,
            "force_row_wise": True,
            "num_threads": 4,
            **config.TREE_PARAMS,
            **params,
        }
        self.rounds = rounds

    def features(self, table: pd.DataFrame) -> pd.DataFrame:
        data = table[self.columns].copy()
        data["district"] = pd.Categorical(data["district"], self.districts)
        data["home_type"] = pd.Categorical(data["home_type"], config.LVR_HOME_TYPES)
        for column in data.columns.difference(["district", "home_type"]):
            data[column] = data[column].astype("float64")
        return data

    def target(self, table: pd.DataFrame) -> pd.Series:
        return np.log(table["unit_price"]) - self.hedonic.level(table["sale_quarter"])

    def fit(self, train: pd.DataFrame, valid: pd.DataFrame | None = None) -> "TreeModel":
        """給驗證期資料時，用驗證期誤差決定樹的數量。"""
        self.districts = sorted(train["district"].unique())
        data = lgb.Dataset(self.features(train), self.target(train))
        if valid is None:
            self.booster = lgb.train(self.params, data, self.rounds)
            return self
        check = lgb.Dataset(self.features(valid), self.target(valid), reference=data)
        self.booster = lgb.train(
            {**self.params, "metric": "l1"},
            data,
            self.rounds,
            valid_sets=[check],
            callbacks=[lgb.early_stopping(100, verbose=False)],
        )
        self.rounds = self.booster.best_iteration
        return self

    def predict(self, table: pd.DataFrame) -> pd.Series:
        relative = self.booster.predict(self.features(table))
        return np.exp(relative + self.hedonic.level(table["sale_quarter"]))
