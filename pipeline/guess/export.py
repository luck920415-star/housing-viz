"""從測試期抽題，輸出房價猜猜看的題庫。

執行方式：uv run python -m pipeline.guess.export
先跑過 pipeline.model.train。題庫只有路段名稱與方格中心，沒有門牌、精確座標與實價登錄編號。
"""

import json

import numpy as np
import pandas as pd

from pipeline import config, query_runner
from pipeline.lvr.address import road_key
from pipeline.lvr.geocode import read_doors
from pipeline.model.dataset import cell_center
from pipeline.model.explain import GROUP_LABELS, GROUPS

INPUT_DIR = config.INTERIM_DIR / "model"
OUTPUT_DIR = config.PROCESSED_DIR / "guess"
ADDITION_LABELS = {
    "has_balcony_addition": "陽台外推",
    "has_mezzanine": "夾層",
    "has_rooftop_addition": "頂樓加蓋",
    "has_other_addition": "其他增建",
    "has_unspecified_addition": "沒有寫種類的增建",
}


def cell_key(table: pd.DataFrame) -> pd.Series:
    x = cell_center(table["x"]).astype(int).astype(str)
    y = cell_center(table["y"]).astype(int).astype(str)
    return x + "," + y


def count_neighbors(sales: pd.DataFrame, doors: pd.DataFrame) -> pd.DataFrame:
    """每筆交易的方格裡有幾個門牌，其中同一路段的有幾個。"""
    keys = pd.DataFrame({"cell": cell_key(sales), "road": sales["road"]})
    door_keys = pd.DataFrame({"cell": cell_key(doors), "road": doors["road"]})
    in_cell = door_keys.groupby("cell").size().rename("doors_in_cell")
    on_road = door_keys.groupby(["cell", "road"]).size().rename("doors_on_road")
    counts = keys.join(in_cell, on="cell").join(on_road, on=["cell", "road"])
    return counts[["doors_in_cell", "doors_on_road"]].fillna(0).astype(int)


def allocate(sizes: pd.Series) -> pd.Series:
    """一個行政區的題數依型態的成交比例分配，每種型態至少有規定的題數。"""
    exact = sizes / sizes.sum() * config.GUESS_PER_DISTRICT
    quota = np.floor(exact).astype(int)
    # 無條件捨去後剩下的題數，依小數部分由大到小補
    missing = config.GUESS_PER_DISTRICT - quota.sum()
    quota[(exact - quota).sort_values(ascending=False).index[:missing]] += 1
    while quota.min() < config.GUESS_MIN_PER_TYPE:
        quota[quota.idxmax()] -= 1
        quota[quota.idxmin()] += 1
    if (quota > sizes).any():
        raise ValueError(f"可以出題的交易不夠：{sizes.to_dict()}")
    return quota


def draw(eligible: pd.DataFrame) -> pd.DataFrame:
    """依行政區與型態分層隨機抽樣，同一個門牌最多出一題。"""
    shuffled = eligible.sample(frac=1, random_state=config.GUESS_SEED)
    one_per_building = shuffled.drop_duplicates("building")
    picked = []
    for _, district in one_per_building.groupby("district"):
        # 比例用全部可以出題的交易計算，不受每個門牌一題影響
        same_district = eligible["district"] == district["district"].iloc[0]
        quota = allocate(eligible.loc[same_district, "home_type"].value_counts())
        for home_type, count in quota.items():
            picked.append(district[district["home_type"] == home_type].head(count))
    questions = pd.concat(picked)
    # 再打亂一次才編號，編號看不出行政區
    return questions.sample(frac=1, random_state=config.GUESS_SEED).reset_index(drop=True)


def optional_int(value: float) -> int | None:
    return None if pd.isna(value) else int(value)


def last_train_quarters(count: int) -> list[str]:
    """訓練期最後幾季的第一季與最後一季。"""
    index = json.loads(
        (config.PROCESSED_DIR / "model" / "price_index.json").read_text(encoding="utf-8")
    )
    quarters = [row["quarter"] for row in index][-count:]
    return [quarters[0], quarters[-1]]


def to_record(number: int, row: pd.Series, shap: pd.Series) -> dict:
    """一題的內容。坪數與屋齡取整數，和模型用的值略有差距。"""
    sale_date = row["sale_date"]
    return {
        "id": number,
        "district": row["district"],
        "road": row["road"],
        "lon": row["shown_lon"],
        "lat": row["shown_lat"],
        "mrt_station": row["mrt_station"],
        "mrt_distance": int(row["shown_mrt_distance"]),
        "home_type": row["home_type"],
        "age": int(round(row["age_years"])),
        "floor": int(row["floor"]),
        "total_floors": optional_int(row["total_floors"]),
        "area": int(round(row["area_ping"])),
        "rooms": int(row["rooms"]),
        "living_rooms": int(row["living_rooms"]),
        "bathrooms": int(row["bathrooms"]),
        "has_elevator": bool(row["has_elevator"]),
        "has_management": bool(row["has_management"]),
        "has_parking": bool(row["has_parking"]),
        "additions": [label for name, label in ADDITION_LABELS.items() if row[name]],
        "sale_month": f"{sale_date.year - 1911}-{sale_date.month:02d}",
        "price": round(row["unit_price"], 1),
        "model_price": round(row["opponent"], 1),
        "hint_price": round(row["rule"], 1),
        "base_price": round(float(np.exp(shap["base"])), 2),
        "factors": {name: round(float(np.exp(shap[name])), 4) for name in GROUPS},
    }


def check(records: list[dict]) -> None:
    table = pd.DataFrame(records)
    query_runner.require(
        (table.groupby("district").size() == config.GUESS_PER_DISTRICT).all(), "每區題數不對"
    )
    for record in records:
        product = record["base_price"] * np.prod(list(record["factors"].values()))
        query_runner.require(
            abs(product / record["model_price"] - 1) < 0.005,
            f"第 {record['id']} 題的拆解不等於預測",
        )


def main() -> None:
    test = pd.read_parquet(INPUT_DIR / "test_prediction.parquet")
    shap = pd.read_parquet(INPUT_DIR / "test_shap_opponent.parquet").set_index("sale_id")
    test["road"] = test["address"].map(road_key)
    test = test.join(count_neighbors(test, read_doors()))

    steps = [("測試期", pd.Series(True, index=test.index))]
    steps.append(("單價不是離群值", ~test["is_model_outlier"]))
    steps.append(("門牌比對到號", test["match_level"] == "exact"))
    enough_cell = test["doors_in_cell"] >= config.GUESS_MIN_DOORS_IN_CELL
    steps.append((f"方格內至少 {config.GUESS_MIN_DOORS_IN_CELL} 個門牌", enough_cell))
    enough_road = test["doors_on_road"] >= config.GUESS_MIN_DOORS_ON_ROAD
    steps.append((f"方格內同路段至少 {config.GUESS_MIN_DOORS_ON_ROAD} 個門牌", enough_road))
    keep = pd.Series(True, index=test.index)
    sample_steps = []
    for name, condition in steps:
        keep &= condition
        sample_steps.append({"step": name, "after": int(keep.sum())})

    questions = draw(test[keep])
    records = [
        to_record(number, row, shap.loc[row["sale_id"]])
        for number, (_, row) in enumerate(questions.iterrows(), start=1)
    ]
    check(records)

    opponent = json.loads(
        (config.PROCESSED_DIR / "model" / "opponent.json").read_text(encoding="utf-8")
    )
    meta = {
        "question_count": len(records),
        "per_district": config.GUESS_PER_DISTRICT,
        "round_size": config.GUESS_ROUND_SIZE,
        "cell_meters": config.GUESS_CELL_METERS,
        "distance_step": config.GUESS_DISTANCE_STEP,
        "periods": config.MODEL_PERIODS,
        "hint_quarters": last_train_quarters(config.RULE_QUARTERS),
        "level_quarters": last_train_quarters(config.INDEX_BASE_QUARTERS),
        "opponent_test": next(row for row in opponent if row["period"] == "test"),
        "factor_labels": GROUP_LABELS,
        "sample_steps": sample_steps,
        "sources": [
            config.LVR_SOURCE,
            config.ADDRESS_SOURCE,
            config.MRT_SOURCE,
            config.BOUNDARY_SOURCE,
        ],
    }
    query_runner.write_json(OUTPUT_DIR, "questions", json.dumps(records, ensure_ascii=False))
    query_runner.write_json(OUTPUT_DIR, "meta", json.dumps(meta, ensure_ascii=False, indent=1))
    for step in sample_steps:
        print(f"{step['step']}：{step['after']:,} 筆")
    print(pd.crosstab(questions["district"], questions["home_type"]).to_string())


if __name__ == "__main__":
    main()
