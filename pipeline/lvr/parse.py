"""把實價登錄的文字欄位轉成可以計算的值：民國日期、中文樓層、棟數。"""

import re

import pandas as pd

CHINESE_DIGITS = {
    "一": 1,
    "二": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}

FLOOR_PATTERN = re.compile(r"^(?P<basement>地下)?(?P<number>[一二三四五六七八九十]*)層$")
FLOOR_SEPARATOR = re.compile(r"[，,、]")


def parse_roc_date(text: pd.Series) -> pd.Series:
    """民國年月日（1090415 或 990415）轉成日期，不存在的日期（1090000）回傳空值。"""
    parts = text.str.extract(r"^(?P<year>\d{2,3})(?P<month_day>\d{4})$")
    year = pd.to_numeric(parts["year"]) + 1911
    western = year.astype("Int64").astype("string") + parts["month_day"]
    return pd.to_datetime(western, format="%Y%m%d", errors="coerce")


def chinese_number(text: str) -> int | None:
    """中文數字轉整數，處理到九十九，例如「二十三」是 23。"""
    if text in CHINESE_DIGITS:
        return CHINESE_DIGITS[text]
    tens, separator, ones = text.partition("十")
    if not separator:
        return None
    if (tens and tens not in CHINESE_DIGITS) or (ones and ones not in CHINESE_DIGITS):
        return None
    # 「十二」前面沒有數字，代表一個十
    return CHINESE_DIGITS.get(tens, 1) * 10 + CHINESE_DIGITS.get(ones, 0)


def parse_floors(text: str | float) -> list[int]:
    """移轉層次轉成樓層清單，由小到大，地下室是負數。

    「三層，陽台」是 [3]，「一層，地下一層」是 [-1, 1]。
    陽台、騎樓、電梯樓梯間等附屬空間不是樓層，略過。看不懂的回傳空清單。
    """
    if not isinstance(text, str):
        return []
    floors = set()
    for part in FLOOR_SEPARATOR.split(text):
        match = FLOOR_PATTERN.match(part.strip())
        if not match:
            continue
        if match["basement"]:
            # 「地下層」沒有寫第幾層，當成地下一層
            number = chinese_number(match["number"]) if match["number"] else 1
            if number:
                floors.add(-number)
        else:
            number = chinese_number(match["number"])
            if number:
                floors.add(number)
    return sorted(floors)


def parse_building_count(text: pd.Series) -> pd.Series:
    """「土地2建物1車位1」取出建物的棟數。"""
    return pd.to_numeric(text.str.extract(r"建物(\d+)")[0]).astype("Int64")
