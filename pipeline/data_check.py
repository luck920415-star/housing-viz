"""第一階段：資料可行性檢查。結果印在畫面上，結論寫在 docs/data_check.md。

執行方式：uv run python -m pipeline.data_check
"""

import unicodedata

import pandas as pd
from pyproj import Transformer

from pipeline import config
from pipeline.lvr.address import door_key, lane_key, road_key

LVR_SEASONS = ["109S4", "115S2"]
VACANCY_PERIOD = "114H2"
RESIDENTIAL_TYPES = ("住宅大樓", "華廈", "公寓")

# 公開地標，用來確認座標轉換後落在正確位置
LANDMARKS = {
    "臺北 101": ("信義區", "信義路五段7號"),
    "臺北市政府": ("信義區", "市府路1號"),
    "臺北市立動物園": ("文山區", "新光路二段30號"),
}


def print_title(title: str) -> None:
    print(f"\n=== {title} ===")


def check_vacancy() -> None:
    """各區宅數加總要等於官方全市數字，行政區數也要正確。"""
    print_title(f"低度使用住宅 {VACANCY_PERIOD}：各區加總與全市數字")
    for city_key in config.VACANCY_CITIES:
        city = config.CITIES[city_key]
        pattern = f"*_{VACANCY_PERIOD}_{city.name}.csv"
        path = next((config.RAW_DIR / "vacancy").glob(pattern))
        table = pd.read_csv(path, encoding="utf-8-sig")
        table.columns = ["city", "district", "homes", "rate"]

        is_total = table["district"] == "全區"
        official_total = table.loc[is_total, "homes"].item()
        districts = table[~is_total]
        print(
            f"{city.name}：{len(districts)} 區（應為 {city.district_count}），"
            f"加總 {districts['homes'].sum():,}，官方 {official_total:,}，"
            f"比率 {table.loc[is_total, 'rate'].item()}%"
        )


def read_lvr(season: str) -> pd.DataFrame:
    path = config.RAW_DIR / "lvr" / season / "A_lvr_land_A.csv"
    # 第二列是英文欄名，要跳過
    return pd.read_csv(path, encoding="utf-8-sig", skiprows=[1], dtype=str)


def read_address_points() -> pd.DataFrame:
    """讀門牌位置檔，每個門牌（到號）留一列。"""
    path = next((config.RAW_DIR / "address").glob("*.CSV"))
    raw = pd.read_csv(path, dtype=str, encoding="utf-8").fillna("")
    print_title("臺北市門牌位置資料")
    print(f"{path.name}：{len(raw):,} 列")

    points = pd.DataFrame(
        {
            "district": raw["鄉鎮市區代碼"].map(config.TAIPEI_DISTRICT_CODES),
            "address": raw["街路段"]
            + raw["巷"]
            + raw["弄"]
            + raw["號"].str.partition("號")[0]
            + "號",
            "x": raw["橫座標"].astype(float),
            "y": raw["縱座標"].astype(float),
        }
    )
    grouped = points.groupby(["district", "address"])
    spread = (grouped[["x", "y"]].max() - grouped[["x", "y"]].min()).max(axis=1)
    print(f"到號的門牌：{len(spread):,} 個")
    print(f"同一門牌各樓層座標差超過 1 公尺：{(spread > 1).sum():,} 個")

    doors = grouped[["x", "y"]].first().reset_index()
    doors["door"] = doors["address"].map(door_key)
    doors["lane"] = doors["address"].map(lane_key)
    doors["road"] = doors["address"].map(road_key)
    return doors


def quarter_of(dates: pd.Series) -> pd.Series:
    """民國年月日（例如 1150403）轉成季別（115S2）。"""
    year = dates.str[:-4]
    month = dates.str[-4:-2].astype(int)
    return year + "S" + ((month - 1) // 3 + 1).astype(str)


def match_level(sales: pd.DataFrame, doors: pd.DataFrame) -> pd.Series:
    """依序比對到號、巷弄、路段，回傳每筆交易的比對層級。"""
    level = pd.Series("failed", index=sales.index)
    # 由粗到細，後面比對成功的會蓋掉前面的
    for name, column, make_key in [
        ("road", "road", road_key),
        ("lane", "lane", lane_key),
        ("exact", "door", door_key),
    ]:
        known = set(zip(doors["district"], doors[column], strict=True))
        keys = zip(sales["鄉鎮市區"], sales["土地位置建物門牌"].map(make_key), strict=True)
        # 沒有巷弄的門牌，鍵是空值，不能算比對成功
        matched = [pd.notna(key[1]) and key in known for key in keys]
        level[matched] = name
    return level


def has_private_use_character(text: str) -> bool:
    """造字區的字元在不同電腦上可能顯示不出來，也比對不到。"""
    return any(unicodedata.category(character) == "Co" for character in text)


def check_lvr(doors: pd.DataFrame) -> None:
    for season in LVR_SEASONS:
        sales = read_lvr(season)
        homes = sales[sales["交易標的"].str.startswith("房地")].copy()
        address = homes["土地位置建物門牌"]
        print_title(f"實價登錄 {season}")
        print(f"全部 {len(sales):,} 筆，房地交易 {len(homes):,} 筆")
        in_quarter = quarter_of(sales["交易年月日"]) == season
        print(f"交易日期落在該季的比例：{in_quarter.mean():.1%}")
        print(f"門牌有「號」：{address.str.contains('號').mean():.2%}")
        print(f"門牌是號碼區間（含 ~）：{address.str.contains('[~～]').sum()} 筆")
        print(f"門牌含造字：{address.map(has_private_use_character).sum()} 筆")

        homes["level"] = match_level(homes, doors)
        homes["residential"] = homes["建物型態"].str.startswith(RESIDENTIAL_TYPES)
        for label, subset in [("房地交易", homes), ("其中三種住宅", homes[homes["residential"]])]:
            counts = subset["level"].value_counts()
            parts = [
                f"{name} {counts.get(name, 0):,}（{counts.get(name, 0) / len(subset):.2%}）"
                for name in ["exact", "lane", "road", "failed"]
            ]
            print(f"{label} {len(subset):,} 筆：" + "、".join(parts))

        by_district = homes.groupby("鄉鎮市區")["level"].agg(lambda v: (v == "exact").mean())
        print(f"各區 exact 比率最低：{by_district.idxmin()} {by_district.min():.2%}")


def check_coordinates(doors: pd.DataFrame) -> None:
    print_title("座標轉換後的地標位置（緯度, 經度）")
    twd97 = Transformer.from_crs(config.SOURCE_CRS, config.WEB_CRS, always_xy=True)
    for name, (district, door) in LANDMARKS.items():
        row = doors[(doors["district"] == district) & (doors["door"] == door)].iloc[0]
        lon, lat = twd97.transform(row["x"], row["y"])
        print(f"{name}：{lat:.5f}, {lon:.5f}")


def main() -> None:
    check_vacancy()
    doors = read_address_points()
    check_lvr(doors)
    check_coordinates(doors)


if __name__ == "__main__":
    main()
