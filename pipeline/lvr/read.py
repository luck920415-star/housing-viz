"""讀實價登錄季檔，統一欄名與型別。這一步不排除任何資料。"""

import pandas as pd

from pipeline import config
from pipeline.lvr.parse import parse_building_count, parse_floors, parse_roc_date

COLUMNS = {
    "編號": "sale_id",
    "鄉鎮市區": "district",
    "交易標的": "subject",
    "土地位置建物門牌": "address",
    "交易年月日": "sale_date_text",
    "交易筆棟數": "count_text",
    "移轉層次": "floor_text",
    "總樓層數": "total_floors_text",
    "建物型態": "building_type",
    "主要用途": "main_use",
    "建築完成年月": "built_date_text",
    "建物移轉總面積平方公尺": "building_area",
    "主建物面積": "main_area",
    "附屬建物面積": "auxiliary_area",
    "陽台面積": "balcony_area",
    "車位移轉總面積平方公尺": "parking_area",
    "總價元": "total_price",
    "車位總價元": "parking_price",
    "單價元平方公尺": "official_unit_price",
    "建物現況格局-房": "rooms",
    "建物現況格局-廳": "living_rooms",
    "建物現況格局-衛": "bathrooms",
    "有無管理組織": "has_management",
    "電梯": "has_elevator",
    "備註": "note",
}

NUMBER_COLUMNS = [
    "building_area",
    "main_area",
    "auxiliary_area",
    "balcony_area",
    "parking_area",
    "total_price",
    "parking_price",
    "rooms",
    "living_rooms",
    "bathrooms",
]


def read_season(season: str, lvr_code: str) -> pd.DataFrame:
    """讀一個縣市的一份季檔，全部先當文字。"""
    path = config.RAW_DIR / "lvr" / season / f"{lvr_code.upper()}_lvr_land_A.csv"
    # 第二列是英文欄名，要跳過
    raw = pd.read_csv(path, encoding="utf-8-sig", skiprows=[1], dtype=str)
    missing = set(COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"{season} 缺少欄位：{'、'.join(sorted(missing))}")
    table = raw[list(COLUMNS)].rename(columns=COLUMNS)
    table["file_season"] = season
    return table


def convert_types(table: pd.DataFrame) -> pd.DataFrame:
    """文字轉成數字、日期、樓層與是非欄位。"""
    table = table.copy()
    for column in NUMBER_COLUMNS:
        table[column] = pd.to_numeric(table[column])
    table["note"] = table["note"].fillna("")
    table["sale_date"] = parse_roc_date(table["sale_date_text"])
    table["built_date"] = parse_roc_date(table["built_date_text"])
    table["building_count"] = parse_building_count(table["count_text"])
    table["floors"] = table["floor_text"].map(parse_floors)

    total_floors = table["total_floors_text"].map(parse_floors)
    table["total_floors"] = total_floors.map(lambda floors: floors[-1] if floors else None)
    table["total_floors"] = table["total_floors"].astype("Int64")

    for column in ["has_management", "has_elevator"]:
        # 電梯欄從 109 年第 3 季才開始填，之前是空值，不能當成「無」
        table[column] = table[column].map({"有": True, "無": False}).astype("boolean")
    return table


def read_all() -> pd.DataFrame:
    seasons = [
        read_season(season, config.CITIES[city].lvr_code).assign(city=config.CITIES[city].name)
        for city in config.LVR_CITIES
        for season in config.LVR_SEASONS
    ]
    return convert_types(pd.concat(seasons, ignore_index=True))
