"""比對層級測試。門牌皆為虛構。"""

import pandas as pd

from pipeline.data_check import match_level, quarter_of
from pipeline.lvr.address import door_key, lane_key, road_key


def make_doors(addresses):
    doors = pd.DataFrame({"district": "測試區", "address": addresses})
    doors["door"] = doors["address"].map(door_key)
    doors["lane"] = doors["address"].map(lane_key)
    doors["road"] = doors["address"].map(road_key)
    return doors


def test_match_level_from_exact_to_failed():
    doors = make_doors(["虛構路1號", "虛構路2巷3號"])
    sales = pd.DataFrame(
        {
            "鄉鎮市區": "測試區",
            "土地位置建物門牌": [
                "虛構路１號二樓",
                "虛構路２巷９號",
                "虛構路９９號",
                "別條街９９號",
            ],
        }
    )
    assert match_level(sales, doors).tolist() == ["exact", "lane", "road", "failed"]


def test_quarter_of():
    dates = pd.Series(["1150401", "1150331", "991231"])
    assert quarter_of(dates).tolist() == ["115S2", "115S1", "99S4"]
