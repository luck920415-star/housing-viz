"""讀取空屋之城的原始檔，整理成一列一筆的表格。這裡只做格式整理，不做彙整。"""

import re
from pathlib import Path

import pandas as pd
import pdfplumber

from pipeline import config

RAW_VACANCY_DIR = config.RAW_DIR / "vacancy"
NATIONWIDE = "全國"

# 簡冊的屋齡分組，對應到房屋稅籍資料裡要加總的欄位
AGE_GROUPS = {
    "5年以下": ["1（含）年以下(宅)", "1~5（含）年(宅)"],
    "超過5~10年": ["5~10（含）年(宅)"],
    "超過10~20年": ["10~15（含）年(宅)", "15~20（含）年(宅)"],
    "超過20~30年": ["20~25（含）年(宅)", "25~30（含）年(宅)"],
    "超過30~40年": ["30~40（含）年(宅)"],
    "超過40~50年": ["40~50（含）年(宅)"],
    "超過50年": ["50年以上(宅)"],
}
AREA_GROUPS = ["20坪以下", "超過20~40坪", "超過40~60坪", "超過60~100坪", "超過100坪"]
STOCK_TOTAL_COLUMN = "房屋稅籍住宅類數量(宅)"


def period_to_quarter(period: str) -> str:
    """低度使用住宅的上半年對應第 2 季、下半年對應第 4 季的房屋稅籍住宅數。"""
    year, half = period.split("H")
    return f"{year}Q{int(half) * 2}"


def city_names() -> list[str]:
    return [config.CITIES[key].name for key in config.VACANCY_CITIES]


def find_one(pattern: str) -> Path:
    paths = sorted(RAW_VACANCY_DIR.glob(pattern))
    if len(paths) != 1:
        raise FileNotFoundError(f"{pattern} 應該剛好有 1 個檔案，實際有 {len(paths)} 個")
    return paths[0]


def read_low_use_file(period: str, area: str) -> pd.DataFrame:
    """讀官網查詢下載的 CSV。欄名帶有期別，所以改用固定的名稱。"""
    table = pd.read_csv(find_one(f"*_{period}_{area}.csv"), encoding="utf-8-sig")
    expected = [f"{period}宅數", f"{period}比率(%)"]
    if table.columns[-2:].tolist() != expected:
        raise ValueError(f"{period} {area} 的欄位和檔名的期別不符：{table.columns.tolist()}")
    return table.rename(
        columns={
            "縣市": "city",
            "鄉鎮市區": "district",
            expected[0]: "low_use_homes",
            expected[1]: "low_use_rate",
        }
    ).assign(period=period)


def read_districts() -> pd.DataFrame:
    """各行政區各期的低度使用宅數與比率。district 為「全區」的列是官方全市數字。"""
    tables = []
    for period in config.VACANCY_PERIODS:
        for city in city_names():
            tables.append(read_low_use_file(period, city))
    return pd.concat(tables, ignore_index=True)


def read_cities() -> pd.DataFrame:
    """全國與各縣市各期的低度使用宅數與比率。"""
    tables = [read_low_use_file(period, NATIONWIDE) for period in config.VACANCY_PERIODS]
    return pd.concat(tables, ignore_index=True)


def read_stock() -> pd.DataFrame:
    """房屋稅籍住宅類數量，全國與雙北的縣市、行政區，依屋齡分組。"""
    raw = pd.read_csv(find_one("*依屋齡區分*.csv"), encoding="utf-8-sig", dtype=str)
    raw = raw.rename(columns=lambda name: name.strip())
    area = raw["縣市/地區"].str.replace("台", "臺")

    stock = pd.DataFrame(
        {
            "quarter": raw["資料期別"],
            "city": area.where(area == NATIONWIDE, area.str[:3]),
            "district": area.str[3:],
            "housing_stock": to_number(raw[STOCK_TOTAL_COLUMN]),
        }
    )
    for group, columns in AGE_GROUPS.items():
        stock[group] = sum(to_number(raw[column]) for column in columns)

    keep = stock["city"].isin([NATIONWIDE, *city_names()])
    return stock[keep].reset_index(drop=True)


def to_number(text: pd.Series) -> pd.Series:
    return pd.to_numeric(text.str.replace(",", "").str.strip())


def parse_rate_rows(page_text: str, groups: list[str]) -> pd.DataFrame:
    """從簡冊表 6 或表 7 的文字取出最新一期的比率。

    每個分組連續列出三期（上年同期、上期、本期），所以每三個數字取最後一個。
    """
    rows = []
    for city in [NATIONWIDE, *city_names()]:
        match = re.search(rf"^{city}((?: \d+\.\d+)+)$", page_text, flags=re.MULTILINE)
        if match is None:
            raise ValueError(f"簡冊裡找不到 {city} 的列")
        values = [float(value) for value in match.group(1).split()]
        if len(values) != len(groups) * 3:
            raise ValueError(f"{city} 有 {len(values)} 個數字，應為 {len(groups) * 3} 個")
        for order, (group, rate) in enumerate(zip(groups, values[2::3], strict=True), start=1):
            rows.append(
                {"city": city, "group_order": order, "group_name": group, "low_use_rate": rate}
            )
    return pd.DataFrame(rows)


def read_booklet_rates() -> tuple[pd.DataFrame, pd.DataFrame]:
    """讀最新一期簡冊的屋齡別（表 7）與面積別（表 6）比率。"""
    age = area = None
    with pdfplumber.open(RAW_VACANCY_DIR / config.VACANCY_LATEST_BOOKLET) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if "住宅比率-依總面積分" in text and re.search(r"^表6 ", text, re.MULTILINE):
                area = parse_rate_rows(text, AREA_GROUPS)
            if "住宅比率-依屋齡分" in text and re.search(r"^表7 ", text, re.MULTILINE):
                age = parse_rate_rows(text, list(AGE_GROUPS))
            if age is not None and area is not None:
                period = config.VACANCY_LATEST_PERIOD
                return age.assign(period=period), area.assign(period=period)
    raise ValueError("簡冊裡找不到表 6 或表 7")
