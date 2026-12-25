"""實價登錄文字欄位解析的測試。"""

import pandas as pd
import pytest

from pipeline.lvr.parse import (
    chinese_number,
    parse_building_count,
    parse_floors,
    parse_roc_date,
)


def test_parse_roc_date():
    dates = parse_roc_date(pd.Series(["1090415", "990415", "1090000", "0690631", "", None]))
    assert dates[0] == pd.Timestamp("2020-04-15")
    assert dates[1] == pd.Timestamp("2010-04-15")
    # 不存在的日期、空字串與空值都是空值
    assert dates[2:].isna().all()


@pytest.mark.parametrize(
    ("text", "expected"),
    [("一", 1), ("十", 10), ("十二", 12), ("二十", 20), ("二十三", 23), ("", None), ("全", None)],
)
def test_chinese_number(text, expected):
    assert chinese_number(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("三層", [3]),
        ("三層，陽台", [3]),
        ("一層，騎樓", [1]),
        ("四層，夾層，電梯樓梯間", [4]),
        ("二層，一層", [1, 2]),
        ("一層，地下一層", [-1, 1]),
        ("地下層", [-1]),
        ("二十一層", [21]),
        ("全", []),
        ("見使用執照", []),
        (float("nan"), []),
    ],
)
def test_parse_floors(text, expected):
    assert parse_floors(text) == expected


def test_parse_building_count():
    counts = parse_building_count(pd.Series(["土地2建物1車位1", "土地1建物12車位0"]))
    assert counts.tolist() == [1, 12]
