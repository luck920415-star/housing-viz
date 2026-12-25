"""房價猜猜看的測試。抽題函式用虛構資料，題庫檢查用 data/processed/ 的檔案。"""

import json
import re

import numpy as np
import pandas as pd
import pytest
from pyproj import Transformer

from pipeline import config
from pipeline.guess.export import allocate, count_neighbors, draw
from pipeline.model import dataset


def read_processed(folder: str, name: str) -> list | dict:
    path = config.PROCESSED_DIR / folder / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


QUESTIONS = read_processed("guess", "questions")
META = read_processed("guess", "meta")


def test_allocate_follows_share_and_keeps_minimum():
    quota = allocate(pd.Series({"住宅大樓": 600, "公寓": 390, "華廈": 10}))
    assert quota.sum() == config.GUESS_PER_DISTRICT
    assert quota["華廈"] == config.GUESS_MIN_PER_TYPE
    assert quota["住宅大樓"] > quota["公寓"]


def test_allocate_stops_when_sales_are_not_enough():
    with pytest.raises(ValueError, match="不夠"):
        allocate(pd.Series({"住宅大樓": 100, "公寓": 100, "華廈": 1}))


def test_draw_uses_each_building_once():
    random = np.random.default_rng(0)
    eligible = pd.DataFrame(
        {
            "district": random.choice(["虛構甲區", "虛構乙區"], 600),
            "home_type": random.choice(config.LVR_HOME_TYPES, 600),
            "building": random.integers(0, 200, 600).astype(str),
        }
    )
    questions = draw(eligible)
    assert questions.groupby("district").size().tolist() == [config.GUESS_PER_DISTRICT] * 2
    assert questions["building"].is_unique
    pd.testing.assert_frame_equal(questions, draw(eligible))


def test_count_neighbors_only_counts_the_same_cell():
    doors = pd.DataFrame(
        {
            "x": [10.0, 190.0, 50.0, 210.0],
            "y": [10.0, 190.0, 50.0, 10.0],
            "road": ["虛構路", "虛構路", "別條路", "虛構路"],
        }
    )
    sales = pd.DataFrame({"x": [100.0, 900.0], "y": [100.0, 900.0], "road": "虛構路"})
    counts = count_neighbors(sales, doors)
    assert counts["doors_in_cell"].tolist() == [3, 0]
    assert counts["doors_on_road"].tolist() == [2, 0]


def test_blur_location_hides_position_inside_the_cell():
    size = config.GUESS_CELL_METERS
    homes = pd.DataFrame(
        {
            "x": [302_010.0, 302_190.0, 302_210.0],
            "y": [2_770_010.0, 2_770_190.0, 2_770_010.0],
            "lon": [0.0, 0.0, 0.0],
            "lat": [0.0, 0.0, 0.0],
            "mrt_distance": [312.0, 338.0, 24.0],
        }
    )
    blurred = dataset.blur_location(homes)
    assert blurred["lon"].iloc[0] == blurred["lon"].iloc[1] != blurred["lon"].iloc[2]
    assert blurred["mrt_distance"].tolist() == [300, 350, 0]
    # 方格中心到方格裡任何一點，單一方向最多差半個邊長
    x, _ = Transformer.from_crs(4326, 3826, always_xy=True).transform(
        blurred["lon"].to_numpy(), blurred["lat"].to_numpy()
    )
    assert (abs(x - homes["x"]) <= size / 2 + 1).all()


def test_question_bank_is_balanced():
    table = pd.DataFrame(QUESTIONS)
    assert len(table) == META["question_count"] == 300
    assert table["district"].nunique() == 12
    assert (table.groupby("district").size() == config.GUESS_PER_DISTRICT).all()
    assert (table.groupby(["district", "home_type"]).size() >= config.GUESS_MIN_PER_TYPE).all()
    assert table["id"].tolist() == list(range(1, 301))


def test_questions_come_from_the_test_period():
    first, last = config.MODEL_PERIODS["test"]
    for question in QUESTIONS:
        year, month = question["sale_month"].split("-")
        assert first <= f"{year}Q{(int(month) - 1) // 3 + 1}" <= last


def test_factors_multiply_to_the_model_price():
    for question in QUESTIONS:
        product = question["base_price"] * np.prod(list(question["factors"].values()))
        assert product == pytest.approx(question["model_price"], rel=0.005), question["id"]


def test_question_locations_are_cell_centres():
    table = pd.DataFrame(QUESTIONS)
    to_metres = Transformer.from_crs(4326, 3826, always_xy=True)
    x, y = to_metres.transform(table["lon"].to_numpy(), table["lat"].to_numpy())
    half = config.GUESS_CELL_METERS / 2
    for value in (x, y):
        # 經緯度取到小數五位，約有 1 公尺的誤差
        assert abs(value % config.GUESS_CELL_METERS - half).max() < 1.5
    assert (table["mrt_distance"] % config.GUESS_DISTANCE_STEP == 0).all()


def test_question_bank_has_no_address_or_sale_id():
    allowed = {
        *["id", "district", "road", "lon", "lat", "mrt_station", "mrt_distance", "home_type"],
        *["age", "floor", "total_floors", "area", "rooms", "living_rooms", "bathrooms"],
        *["has_elevator", "has_management", "has_parking", "additions", "sale_month"],
        *["price", "model_price", "hint_price", "base_price", "factors"],
    }
    for question in QUESTIONS:
        assert set(question) == allowed
        assert not re.search(r"\d|[巷弄號]", question["road"]), question["road"]


def test_documents_match_question_bank():
    docs = config.PROJECT_ROOT / "docs"
    cleaning = (docs / "cleaning_log.md").read_text(encoding="utf-8")
    for step in META["sample_steps"]:
        assert f"| {step['step']} | {step['after']:,} |" in cleaning, step["step"]

    model_card = (docs / "model_card.md").read_text(encoding="utf-8")
    periods = {"valid": "驗證", "test": "測試"}
    for row in read_processed("model", "opponent"):
        scores = [row[key] for key in ("median_ape", "mean_ape", "within_10_percent")]
        cells = " | ".join(f"{score:.2%}" for score in scores)
        assert f"| {periods[row['period']]} | {cells} |" in model_card, row["period"]


def test_analysis_notes_match_output():
    """docs/analysis_age.md 是寫短分析用的數字，要和輸出檔相同。"""
    document = (config.PROJECT_ROOT / "docs" / "analysis_age.md").read_text(encoding="utf-8")
    for row in read_processed("lvr", "age_relative"):
        price = "－" if row["median_price"] is None else f"{row['median_price']:.1f}"
        ratio = "－" if row["median_ratio"] is None else f"{row['median_ratio']:.3f}"
        cells = f"| {row['home_type']} | {row['group_name']} | {row['sale_count']:,} |"
        assert f"{cells} {price} | {ratio} |" in document, cells
    for row in read_processed("lvr", "age_district"):
        if row["gap_percent"] is None:
            continue
        cells = f"| {row['district']} | {row['younger_price']:.1f} | {row['older_price']:.1f} |"
        assert cells in document, cells
