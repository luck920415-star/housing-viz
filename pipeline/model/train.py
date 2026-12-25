"""訓練三個模型、比較表現、拆解 LightGBM 的預測，並輸出給網站與說明文件用的數字。

執行方式：uv run python -m pipeline.model.train
先跑過 pipeline.lvr.build 與 pipeline.lvr.geocode。
所有選擇（樹的數量與大小）只看驗證期，測試期只在最後評估一次。
"""

import json

import numpy as np
import pandas as pd

from pipeline import config, query_runner
from pipeline.model import dataset
from pipeline.model.evaluate import error_gap_interval, summarize
from pipeline.model.explain import explain, importance
from pipeline.model.models import TREE_FEATURES, HedonicModel, MedianRule, TreeModel

INTERIM_DIR = config.INTERIM_DIR / "model"
OUTPUT_DIR = config.PROCESSED_DIR / "model"
MODEL_LABELS = {"rule": "同區同型態中位數", "hedonic": "特徵價格迴歸", "tree": "LightGBM"}


def choose_tree(
    train: pd.DataFrame, valid: pd.DataFrame, hedonic: HedonicModel
) -> tuple[TreeModel, pd.DataFrame]:
    """每組設定都用驗證期決定樹的數量，再取驗證期中位數誤差最小的一組。"""
    models = []
    rows = []
    for params in config.TREE_CANDIDATES:
        model = TreeModel(hedonic, params).fit(train, valid)
        models.append(model)
        score = summarize(valid["unit_price"], model.predict(valid))
        rows.append({**params, "rounds": model.rounds, **score})
    tuning = pd.DataFrame(rows)
    best = tuning["median_ape"].idxmin()
    tuning["is_chosen"] = tuning.index == best
    return models[best], tuning


def compare_levels(train: pd.DataFrame, valid: pd.DataFrame) -> pd.DataFrame:
    """用訓練期最後幾季的平均當價格水準，在驗證期的表現。"""
    rows = []
    for quarters in config.INDEX_BASE_CANDIDATES:
        model = HedonicModel(quarters).fit(train)
        rows.append({"quarters": quarters, **summarize(valid["unit_price"], model.predict(valid))})
    table = pd.DataFrame(rows)
    return table.assign(is_chosen=table["quarters"] == config.INDEX_BASE_QUARTERS)


def score_models(table: pd.DataFrame, group: str | None = None) -> pd.DataFrame:
    """三個模型的指標。有 group 時逐組計算。"""
    parts = [("全部", table)] if group is None else list(table.groupby(group))
    rows = []
    for value, part in parts:
        for name in MODEL_LABELS:
            row = {"model": name, **summarize(part["unit_price"], part[name])}
            rows.append(row if group is None else {group: value, **row})
    return pd.DataFrame(rows)


def compare_alternatives(
    train: pd.DataFrame, valid: pd.DataFrame, test: pd.DataFrame, chosen: TreeModel
) -> pd.DataFrame:
    """只供說明的對照，不影響選用的模型。"""
    params = {name: chosen.params[name] for name in config.TREE_CANDIDATES[0]}
    rows = []

    def add(name: str, label: str, model: MedianRule | HedonicModel | TreeModel) -> None:
        score = summarize(test["unit_price"], model.predict(test))
        rows.append({"case": name, "label": label, **score})

    without_point = [name for name in TREE_FEATURES if name not in ("lon", "lat")]
    without_place = [name for name in without_point if name != "mrt_distance"]
    for name, label, columns in [
        ("no_coordinates", "LightGBM，不用經緯度", without_point),
        ("no_location", "LightGBM，不用經緯度與捷運距離", without_place),
    ]:
        add(name, label, TreeModel(chosen.hedonic, params, columns=columns).fit(train, valid))

    # 把驗證期併入訓練，價格水準與樣本都更接近測試期
    longer = pd.concat([train, valid[~dataset.is_outlier(valid, train)]])
    hedonic = HedonicModel().fit(longer)
    add("refit_rule", "同區同型態中位數，訓練到 114Q2", MedianRule().fit(longer))
    add("refit_hedonic", "特徵價格迴歸，訓練到 114Q2", hedonic)
    add(
        "refit_tree",
        "LightGBM，訓練到 114Q2",
        TreeModel(hedonic, params, chosen.rounds).fit(longer),
    )
    return pd.DataFrame(rows)


def describe_hedonic(model: HedonicModel) -> tuple[pd.DataFrame, pd.DataFrame]:
    """迴歸係數，以及以第一季為 100 的房價指數。"""
    result = model.result
    terms = pd.DataFrame(
        {
            "term": result.params.index,
            "coefficient": result.params.to_numpy().round(6),
            "standard_error": result.bse.to_numpy().round(6),
        }
    )
    terms = terms[~terms["term"].str.contains("sale_quarter")].reset_index(drop=True)
    index = np.exp(model.index - model.index.iloc[0]) * 100
    return terms, pd.DataFrame({"quarter": index.index, "index": index.round(1).to_numpy()})


def write_table(name: str, table: pd.DataFrame) -> None:
    query_runner.write_json(
        OUTPUT_DIR, name, table.to_json(orient="records", force_ascii=False, indent=1)
    )


def main() -> None:
    log = dataset.load()
    table = log.table
    train = table[table["period"] == "train"]
    log_steps = log.to_frame()
    outlier = dataset.is_outlier(table, train)
    train = train[~outlier.loc[train.index]]
    valid = table[table["period"] == "valid"]
    test = table[table["period"] == "test"]

    rule = MedianRule().fit(train)
    hedonic = HedonicModel().fit(train)
    tree, tuning = choose_tree(train, valid, hedonic)

    scored = {}
    for name, rows in [("valid", valid), ("test", test)]:
        scored[name] = rows.assign(
            rule=rule.predict(rows), hedonic=hedonic.predict(rows), tree=tree.predict(rows)
        )
    result = scored["test"].assign(
        is_model_outlier=outlier.loc[test.index],
        building_seen=test["building"].isin(train["building"]),
    )

    # 猜題的對手沿用選好的設定，但訓練與預測都只用模糊後的位置
    params = {name: tree.params[name] for name in config.TREE_CANDIDATES[0]}
    blurred = {
        name: dataset.blur_location(rows)
        for name, rows in [("train", train), ("valid", valid), ("test", test)]
    }
    opponent = TreeModel(hedonic, params).fit(blurred["train"], blurred["valid"])
    opponent_scores = pd.DataFrame(
        [
            {
                "period": name,
                **summarize(blurred[name]["unit_price"], opponent.predict(blurred[name])),
            }
            for name in ("valid", "test")
        ]
    )
    shown = blurred["test"][["lon", "lat", "mrt_distance"]].add_prefix("shown_")
    result = result.join(shown).assign(opponent=opponent.predict(blurred["test"]))

    contribution = explain(tree, test)
    terms, index = describe_hedonic(hedonic)
    overall = pd.concat(
        [score_models(rows).assign(period=name) for name, rows in scored.items()], ignore_index=True
    )

    write_table("sample_steps", log_steps)
    write_table("metrics", overall)
    write_table("metrics_by_district", score_models(result, "district"))
    write_table("metrics_by_home_type", score_models(result, "home_type"))
    write_table("metrics_by_building_seen", score_models(result, "building_seen"))
    write_table("opponent", opponent_scores)
    write_table("tuning", tuning)
    write_table("level_tuning", compare_levels(train, valid))
    write_table("alternatives", compare_alternatives(train, valid, test, tree))
    write_table("hedonic_terms", terms)
    write_table("price_index", index)
    write_table("shap_importance", importance(contribution))
    meta = {
        "periods": {
            name: {"first": first, "last": last}
            for name, (first, last) in config.MODEL_PERIODS.items()
        },
        "sales": {"train": len(train), "valid": len(valid), "test": len(test)},
        "train_outliers": int(outlier[table["period"] == "train"].sum()),
        "test_outliers": int(outlier[table["period"] == "test"].sum()),
        "models": MODEL_LABELS,
        "hedonic_r_squared": round(float(hedonic.result.rsquared), 3),
        "tree_rounds": tree.rounds,
        "error_gap_interval": {
            name: error_gap_interval(result, name, "tree") for name in ("rule", "hedonic")
        },
        "filled_elevators": int(table["is_elevator_filled"].sum()),
        "missing_total_floors": int(table["total_floors"].isna().sum()),
        "location_levels": table["match_level"].value_counts().to_dict(),
        "excluded_stations": config.MRT_EXCLUDED_STATIONS,
        "sources": [config.LVR_SOURCE, config.ADDRESS_SOURCE, config.MRT_SOURCE],
    }
    query_runner.write_json(OUTPUT_DIR, "meta", json.dumps(meta, ensure_ascii=False, indent=1))

    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    result.to_parquet(INTERIM_DIR / "test_prediction.parquet", index=False)
    contribution.assign(sale_id=test["sale_id"]).to_parquet(
        INTERIM_DIR / "test_shap.parquet", index=False
    )
    explain(opponent, blurred["test"]).assign(sale_id=test["sale_id"]).to_parquet(
        INTERIM_DIR / "test_shap_opponent.parquet", index=False
    )
    tree.booster.save_model(INTERIM_DIR / "tree.txt")

    print(log_steps.to_string(index=False))
    print(overall.to_string(index=False))
    print(opponent_scores.assign(model="opponent").to_string(index=False))


if __name__ == "__main__":
    main()
