"""門牌正規化測試。門牌皆為虛構。"""

import pytest

from pipeline.lvr.address import door_key, lane_key, normalize, road_key


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("臺北市測試區虛構路一段１２３號四樓之５", "虛構路一段123號四樓之5"),
        ("台北市測試區虛構路1段123號", "虛構路一段123號"),
        ("虛構路二段６巷７弄８號", "虛構路二段6巷7弄8號"),
        ("虛構舘路９號", "虛構館路9號"),
        ("臺北市測試區虛構里虛構路９號", "虛構路9號"),
        ("臺北市測試區測試區虛構路９號", "虛構路9號"),
        ("臺北市測試區?m門街９９９９號", "廈門街9999號"),
        ("臺北市測試區公?路９９９９號", "公館路9999號"),
        ("虛構\ue16d路９號", "虛構館路9號"),
    ],
)
def test_normalize(raw, expected):
    assert normalize(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("虛構路９號七樓之５", "虛構路9號"),
        ("虛構路９之２號", "虛構路9之2號"),
        ("虛構段一小段123地號", "虛構段一小段123地號"),
        ("虛構路", None),
    ],
)
def test_door_key(raw, expected):
    assert door_key(raw) == expected


def test_lane_and_road_keys():
    assert lane_key("虛構大道八段１２巷３弄４號") == "虛構大道八段12巷3弄"
    assert lane_key("虛構大道八段１２巷４號") == "虛構大道八段12巷"
    assert lane_key("虛構街４號") is None
    assert road_key("虛構大道八段１２巷３弄４號") == "虛構大道八段"
    assert road_key("虛構街４號") == "虛構街"
