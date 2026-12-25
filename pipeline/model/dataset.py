"""建模用的資料：併入座標與捷運距離、排除不完整的交易、切分期間。"""

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from pipeline import config
from pipeline.lvr.address import door_key
from pipeline.lvr.clean import CleaningLog

INPUT_DIR = config.INTERIM_DIR / "lvr"


def read_mrt_exits() -> pd.DataFrame:
    """捷運出入口，排除分析期間還沒通車的車站，座標轉成公尺。"""
    path = config.RAW_DIR / "mrt" / config.MRT_FILE
    raw = pd.read_csv(path, encoding="cp950")
    station = raw["出入口名稱"].str.replace(r"(?:站)?出口.*$", "", regex=True).str.strip()
    exits = pd.DataFrame(
        {
            # 台北車站的 M1 到 M8 是出口編號，不是站名
            "station": station.str.replace(r"^(台北車站)M\d+$", r"\1", regex=True),
            "lon": raw["經度"],
            "lat": raw["緯度"],
        }
    )
    missing = set(config.MRT_EXCLUDED_STATIONS) - set(exits["station"])
    if missing:
        raise ValueError(f"找不到要排除的車站：{'、'.join(missing)}")
    exits = exits[~exits["station"].isin(config.MRT_EXCLUDED_STATIONS)].reset_index(drop=True)
    count = exits["station"].nunique()
    if count != config.MRT_STATION_COUNT:
        raise ValueError(
            f"{config.MRT_FILE} 有 {count} 個車站，設定是 {config.MRT_STATION_COUNT} 個。"
            "請先確認新車站的通車日，再改 config.py 的 MRT_EXCLUDED_STATIONS 或 MRT_STATION_COUNT"
        )
    points = gpd.GeoSeries.from_xy(exits["lon"], exits["lat"], crs=config.WEB_CRS)
    metric = points.to_crs(config.SOURCE_CRS)
    return exits.assign(x=metric.x, y=metric.y)


def nearest_exit(table: pd.DataFrame, exits: pd.DataFrame) -> pd.DataFrame:
    """到最近捷運出入口的直線距離（公尺）與站名。沒有座標的是空值。"""
    located = table["x"].notna()
    distance, index = cKDTree(exits[["x", "y"]]).query(table.loc[located, ["x", "y"]])
    result = pd.DataFrame({"mrt_distance": np.nan, "mrt_station": None}, index=table.index)
    result.loc[located, "mrt_distance"] = distance
    result.loc[located, "mrt_station"] = exits["station"].to_numpy()[index]
    return result


def cell_center(coordinate: pd.Series) -> pd.Series:
    """TWD97 座標（公尺）所在方格的中心。"""
    size = config.GUESS_CELL_METERS
    return coordinate // size * size + size / 2


def blur_location(table: pd.DataFrame) -> pd.DataFrame:
    """把位置換成玩家看得到的樣子：方格中心，以及取整的捷運距離。"""
    points = gpd.GeoSeries.from_xy(
        cell_center(table["x"]), cell_center(table["y"]), crs=config.SOURCE_CRS, index=table.index
    ).to_crs(config.WEB_CRS)
    step = config.GUESS_DISTANCE_STEP
    return table.assign(
        lon=points.x.round(5),
        lat=points.y.round(5),
        mrt_distance=(table["mrt_distance"] / step).round() * step,
    )


def fill_known_values(table: pd.DataFrame) -> pd.DataFrame:
    """109 年前兩季沒有電梯欄位，依型態的定義補：公寓沒有電梯，華廈與住宅大樓有。"""
    by_type = table["home_type"] != "公寓"
    return table.assign(
        is_elevator_filled=table["has_elevator"].isna(),
        has_elevator=table["has_elevator"].fillna(by_type).astype(bool),
    )


def assign_period(quarter: pd.Series) -> pd.Series:
    """交易季別對應到訓練、驗證、測試期，都不是的是空值。"""
    period = pd.Series(None, index=quarter.index, dtype="object")
    for name, (first, last) in config.MODEL_PERIODS.items():
        period[quarter.between(first, last)] = name
    return period


def load() -> CleaningLog:
    """回傳建模樣本與每道篩選的筆數。"""
    sales = pd.read_parquet(INPUT_DIR / "sale.parquet")
    location = pd.read_parquet(INPUT_DIR / "location.parquet")
    table = sales.merge(location, on="sale_id", validate="one_to_one")
    table = table.join(nearest_exit(table, read_mrt_exits()))
    table = fill_known_values(table)
    table["building"] = table["district"] + table["address"].map(door_key)
    table["period"] = assign_period(table["sale_quarter"])

    log = CleaningLog(table)
    log.keep("在訓練、驗證或測試期", log.table["period"].notna())
    log.keep("有完工日期", log.table["age_years"].notna())
    log.keep(f"不小於 {config.LVR_TINY_PING} 坪", ~log.table["is_tiny_area"])
    log.keep("找得到座標", log.table["x"].notna())
    log.table = log.table.reset_index(drop=True)
    return log


def is_outlier(table: pd.DataFrame, train: pd.DataFrame) -> pd.Series:
    """同區同型態的相對單價超出訓練期四分位距的幾倍。

    相對單價是 log(單價) 減去當季全市中位數，避免把漲價後的一般成交當成離群值。
    """
    keys = ["district", "home_type"]

    def relative_price(rows: pd.DataFrame) -> pd.Series:
        city_median = rows.groupby("sale_quarter")["unit_price"].transform("median")
        return np.log(rows["unit_price"] / city_median)

    bounds = relative_price(train).groupby([train[key] for key in keys]).quantile([0.25, 0.75])
    bounds = bounds.unstack().rename(columns={0.25: "lower", 0.75: "upper"})
    limits = table[keys].join(bounds, on=keys)
    margin = config.MODEL_OUTLIER_IQR * (limits["upper"] - limits["lower"])
    relative = relative_price(table)
    return (relative < limits["lower"] - margin) | (relative > limits["upper"] + margin)
