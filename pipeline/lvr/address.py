"""門牌正規化：讓實價登錄與門牌位置資料的寫法一致，才能互相比對。

比對用的鍵只到「號」，不含樓層，因為同一門牌各樓層的座標相同。
"""

import re
import unicodedata

CHINESE_DIGITS = "零一二三四五六七八九"

# 同一個字的不同寫法，統一成同一個。\ue16d 與 \ue03c 是實價登錄檔裡的造字，
# 分別出現在北投區公舘路與中正區厦門街。
VARIANTS = str.maketrans({"台": "臺", "舘": "館", "\ue16d": "館", "厦": "廈", "\ue03c": "廈"})

ARABIC_SECTION = re.compile(r"(\d+)段")
CITY_PREFIX = re.compile(r"^臺北市")
DISTRICT_PREFIX = re.compile(r"^(?:..區)+")
VILLAGE_PREFIX = re.compile(r"^..里(?=.+[路街])")

# 有些季檔的造字變成問號或方框，只剩前後文可以判斷是哪條路
LOST_CHARACTERS = [
    (re.compile(r"[?□]m?門街"), "廈門街"),
    (re.compile(r"公[?□]路"), "公館路"),
]

ROAD_PATTERN = re.compile(r"^(?P<road>.*?(?:段|路|街|大道))(?=\d|臨|$)")
LANE_PATTERN = re.compile(r"^(?P<lane>.*?\d+巷(?:\d+弄)?)")


def _section_to_chinese(match: re.Match) -> str:
    """把「1段」改成「一段」。臺北市的路段都在十段以內。"""
    number = int(match.group(1))
    if 1 <= number <= 9:
        return f"{CHINESE_DIGITS[number]}段"
    return match.group(0)


def normalize(address: str) -> str:
    """統一全形半形、異體字、段的數字，並去掉縣市、行政區與里。"""
    text = unicodedata.normalize("NFKC", address)
    text = re.sub(r"\s+", "", text)
    text = text.translate(VARIANTS)
    text = CITY_PREFIX.sub("", text)
    text = DISTRICT_PREFIX.sub("", text)
    text = VILLAGE_PREFIX.sub("", text)
    for pattern, road in LOST_CHARACTERS:
        text = pattern.sub(road, text)
    text = ARABIC_SECTION.sub(_section_to_chinese, text)
    return text


def door_key(address: str) -> str | None:
    """取到第一個「號」為止，例如「虛構路12號七樓之5」變成「虛構路12號」。"""
    text = normalize(address)
    door, separator, _ = text.partition("號")
    if not separator:
        return None
    return door + "號"


def lane_key(address: str) -> str | None:
    """取到巷或弄，沒有巷就回傳 None。"""
    match = LANE_PATTERN.match(normalize(address))
    return match.group("lane") if match else None


def road_key(address: str) -> str | None:
    """取到路段。"""
    match = ROAD_PATTERN.match(normalize(address))
    return match.group("road") if match else None
