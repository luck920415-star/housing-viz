"""把清理後的交易用門牌比對出座標，存成 Parquet，並列出各比對層級的筆數。

執行方式：uv run python -m pipeline.lvr.geocode
各層級的筆數輸出到 data/processed/lvr/geocode_levels.json。
data/interim/lvr/location.parquet 有精確座標，只留在本機，不進 git 也不給前端。
"""

import geopandas as gpd
import pandas as pd

from pipeline import config, query_runner
from pipeline.lvr.address import door_key, lane_key, road_key

OUTPUT_DIR = config.INTERIM_DIR / "lvr"
# 由細到粗，前面比對到的就不再往後比
LEVELS = {"exact": ("door", door_key), "lane": ("lane", lane_key), "road": ("road", road_key)}


def read_points() -> pd.DataFrame:
    """讀臺北市門牌位置檔，一層樓一列。"""
    path = config.RAW_DIR / "address" / config.ADDRESS_FILE
    raw = pd.read_csv(path, dtype=str, encoding="utf-8").fillna("")
    number = raw["號"].str.partition("號")[0] + "號"
    return pd.DataFrame(
        {
            "district": raw["鄉鎮市區代碼"].map(config.TAIPEI_DISTRICT_CODES),
            "address": raw["街路段"] + raw["巷"] + raw["弄"] + number,
            "x": raw["橫座標"].astype(float),
            "y": raw["縱座標"].astype(float),
        }
    )


def read_doors() -> pd.DataFrame:
    """同一個門牌（到號）各樓層合併成一列。"""
    points = read_points()
    doors = points.groupby(["district", "address"], as_index=False)[["x", "y"]].first()
    for column, make_key in LEVELS.values():
        doors[column] = doors["address"].map(make_key)
    return doors


def match(sales: pd.DataFrame, doors: pd.DataFrame) -> pd.DataFrame:
    """依序比對到號、巷弄、路段。巷弄與路段用範圍內所有門牌座標的中位數代表。"""
    result = sales[["sale_id", "district", "address"]].copy()
    result["match_level"] = "failed"
    result["x"] = float("nan")
    result["y"] = float("nan")
    for level, (column, make_key) in LEVELS.items():
        centers = doors.dropna(subset=column).groupby(["district", column])[["x", "y"]].median()
        waiting = result[result["match_level"] == "failed"]
        keys = pd.DataFrame(
            {"district": waiting["district"], column: waiting["address"].map(make_key)}
        )
        found = keys.join(centers, on=["district", column]).dropna(subset="x")
        result.loc[found.index, ["x", "y"]] = found[["x", "y"]]
        result.loc[found.index, "match_level"] = level
    return result.drop(columns=["district", "address"])


def add_lon_lat(table: pd.DataFrame) -> pd.DataFrame:
    points = gpd.GeoSeries.from_xy(table["x"], table["y"], crs=config.SOURCE_CRS)
    web = points.to_crs(config.WEB_CRS)
    return table.assign(lon=web.x, lat=web.y)


def outside_district(located: pd.DataFrame) -> pd.DataFrame:
    """座標不在登記行政區裡的交易。界線簡化過，剛好在邊界上的可能有誤差。"""
    districts = gpd.read_file(config.PROCESSED_DIR / "vacancy" / "districts.geojson")
    districts = districts[districts["city"] == "臺北市"][["district", "geometry"]]
    points = gpd.GeoDataFrame(
        located, geometry=gpd.points_from_xy(located["lon"], located["lat"]), crs=config.WEB_CRS
    )
    joined = points.sjoin(
        districts.rename(columns={"district": "located_in"}), how="left", predicate="within"
    )
    return joined[joined["located_in"] != joined["district"]]


def main() -> None:
    sales = pd.read_parquet(OUTPUT_DIR / "sale.parquet")
    location = add_lon_lat(match(sales, read_doors()))
    location.to_parquet(OUTPUT_DIR / "location.parquet", index=False)

    counts = location["match_level"].value_counts().reindex([*LEVELS, "failed"], fill_value=0)
    levels = pd.DataFrame(
        {
            "level": counts.index,
            "sales": counts.to_numpy(),
            "share": (counts / len(location)).round(4).to_numpy(),
        }
    )
    query_runner.write_json(
        config.PROCESSED_DIR / "lvr", "geocode_levels", levels.to_json(orient="records", indent=1)
    )
    for level, count in counts.items():
        print(f"{level:7}{count:>8,} 筆（{count / len(location):.2%}）")

    exact = location[location["match_level"] == "exact"].merge(sales[["sale_id", "district"]])
    print(f"到號但座標不在登記的行政區：{len(outside_district(exact))} 筆")


if __name__ == "__main__":
    main()
