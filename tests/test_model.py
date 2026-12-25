"""模型程式的測試。資料都是隨機產生的虛構交易。"""

import json
import re
from itertools import combinations
from math import factorial

import lightgbm as lgb
import numpy as np
import pandas as pd
import pytest

from pipeline import config
from pipeline.lvr import geocode
from pipeline.lvr.address import door_key, lane_key, road_key
from pipeline.model import dataset
from pipeline.model.evaluate import summarize
from pipeline.model.explain import GROUP_LABELS, GROUPS, explain
from pipeline.model.models import FLAGS, TREE_FEATURES, HedonicModel, MedianRule, TreeModel
from pipeline.model.train import MODEL_LABELS

QUARTERS = ["112Q4", "113Q1", "113Q2", "113Q3", "113Q4"]


def make_sales(size: int = 600, seed: int = 0) -> pd.DataFrame:
    random = np.random.default_rng(seed)
    table = pd.DataFrame(
        {
            "sale_quarter": random.choice(QUARTERS, size),
            "district": random.choice(["大安區", "北投區", "文山區"], size),
            "home_type": random.choice(config.LVR_HOME_TYPES, size),
            "building": random.integers(0, 200, size).astype(str),
            "lon": random.uniform(121.5, 121.6, size),
            "lat": random.uniform(25.0, 25.1, size),
            "mrt_distance": random.uniform(20, 2000, size),
            "has_elevator": random.random(size) < 0.5,
            "age_years": random.uniform(0, 50, size),
            "floor": random.integers(1, 12, size),
            "total_floors": pd.array(random.integers(4, 20, size), dtype="Int64"),
            "area_ping": random.uniform(8, 60, size),
            "rooms": random.integers(0, 5, size),
            "living_rooms": random.integers(0, 3, size),
            "bathrooms": random.integers(1, 4, size),
            **{name: random.random(size) < 0.3 for name in FLAGS},
        }
    )
    price = 80 - 0.5 * table["age_years"] + 10 * (table["district"] == "大安區")
    return table.assign(unit_price=price * random.lognormal(0, 0.05, size))


def test_assign_period_follows_config():
    quarters = pd.Series(["108Q4", "109Q1", "113Q4", "114Q1", "114Q2", "114Q3", "115Q1", "115Q2"])
    expected = ["", "train", "train", "valid", "valid", "test", "test", ""]
    assert dataset.assign_period(quarters).fillna("").tolist() == expected


def test_nearest_exit_uses_metres_and_keeps_missing():
    homes = pd.DataFrame({"x": [0.0, 90.0, np.nan], "y": [30.0, 0.0, np.nan]})
    exits = pd.DataFrame({"station": ["虛構甲", "虛構乙"], "x": [0.0, 100.0], "y": [0.0, 0.0]})
    result = dataset.nearest_exit(homes, exits)
    assert result["mrt_distance"].tolist()[:2] == [30.0, 10.0]
    assert result["mrt_station"].tolist()[:2] == ["虛構甲", "虛構乙"]
    assert pd.isna(result["mrt_distance"].iloc[2])


def test_read_mrt_exits_drops_unopened_stations(tmp_path, monkeypatch):
    folder = tmp_path / "mrt"
    folder.mkdir()
    lines = ["項次,出入口名稱,出入口編號,經度,緯度,是否為無障礙用"]
    lines += ["1,虛構站出口1,1,121.5,25.0,否", "2,未通車站出口1,1,121.6,25.0,否"]
    (folder / config.MRT_FILE).write_text("\n".join(lines), encoding="cp950")
    monkeypatch.setattr(config, "RAW_DIR", tmp_path)
    monkeypatch.setattr(config, "MRT_EXCLUDED_STATIONS", ["未通車"])
    monkeypatch.setattr(config, "MRT_STATION_COUNT", 1)
    assert dataset.read_mrt_exits()["station"].tolist() == ["虛構"]
    monkeypatch.setattr(config, "MRT_STATION_COUNT", 2)
    with pytest.raises(ValueError, match="通車日"):
        dataset.read_mrt_exits()
    monkeypatch.setattr(config, "MRT_EXCLUDED_STATIONS", ["不存在"])
    with pytest.raises(ValueError, match="不存在"):
        dataset.read_mrt_exits()


def test_outlier_bounds_come_from_training_rows_only():
    train = make_sales()
    later = make_sales(seed=1).assign(sale_quarter="114Q3")
    # 一整區都漲三倍時，用自己的分布看不出異常，用訓練期的門檻才看得出來
    later.loc[later["district"] == "文山區", "unit_price"] *= 3
    result = dataset.is_outlier(later, train)
    assert result[later["district"] == "文山區"].mean() > 0.9


def test_median_rule_uses_last_four_quarters_and_falls_back():
    train = pd.DataFrame(
        {
            "sale_quarter": ["112Q4"] * 10 + ["113Q1", "113Q2", "113Q3", "113Q4"] * 5,
            "district": ["大安區"] * 29 + ["北投區"],
            "home_type": "公寓",
            "unit_price": [500.0] * 10 + [100.0] * 19 + [40.0],
        }
    )
    model = MedianRule().fit(train)
    homes = pd.DataFrame({"district": ["大安區", "北投區"], "home_type": "公寓"})
    # 北投區只有一筆，改用全市公寓的中位數
    assert model.predict(homes).tolist() == [100.0, 100.0]


def test_prediction_after_training_uses_fixed_price_level():
    model = HedonicModel().fit(make_sales())
    home = make_sales(1, seed=5)
    prices = [
        model.predict(home.assign(sale_quarter=quarter)).iloc[0]
        for quarter in ["114Q3", "114Q4", "115Q1"]
    ]
    assert prices[0] == pytest.approx(prices[1]) == pytest.approx(prices[2])
    assert model.base_level == pytest.approx(model.index[["113Q3", "113Q4"]].mean())


def test_shap_groups_cover_every_feature_and_add_up():
    grouped = [column for columns in GROUPS.values() for column in columns]
    assert sorted(grouped) == sorted(TREE_FEATURES)
    assert list(GROUPS) == list(GROUP_LABELS)

    train = make_sales()
    tree = TreeModel(HedonicModel().fit(train), {"num_leaves": 7}, rounds=20).fit(train)
    homes = make_sales(30, seed=2).assign(sale_quarter="114Q3")
    contribution = explain(tree, homes)
    np.testing.assert_allclose(np.exp(contribution.sum(axis=1)), tree.predict(homes))


def expected_value(node: dict, row: np.ndarray, known: set[int]) -> float:
    """只知道部分特徵時，一棵樹的期望值。不知道的分支依訓練筆數加權。"""
    if "leaf_value" in node:
        return node["leaf_value"]
    left, right = node["left_child"], node["right_child"]
    if node["split_feature"] in known:
        goes_left = row[node["split_feature"]] <= node["threshold"]
        return expected_value(left if goes_left else right, row, known)
    sizes = [child.get("leaf_count", child.get("internal_count")) for child in (left, right)]
    values = [expected_value(child, row, known) for child in (left, right)]
    return float(np.average(values, weights=sizes))


def test_lightgbm_contribution_equals_exhaustive_shapley_values():
    random = np.random.default_rng(3)
    features = random.normal(size=(400, 3))
    target = features[:, 0] * features[:, 1] + features[:, 2]
    params = {"num_leaves": 6, "verbosity": -1, "seed": 1, "num_threads": 1}
    booster = lgb.train(params, lgb.Dataset(features, target), 5)
    trees = [tree["tree_structure"] for tree in booster.dump_model()["tree_info"]]

    row = features[7]
    total = lambda known: sum(expected_value(tree, row, known) for tree in trees)  # noqa: E731
    names = {0, 1, 2}
    for feature in names:
        value = 0.0
        for size in range(3):
            weight = factorial(size) * factorial(2 - size) / factorial(3)
            for others in combinations(names - {feature}, size):
                value += weight * (total({*others, feature}) - total(set(others)))
        contribution = booster.predict(row.reshape(1, -1), pred_contrib=True)[0][feature]
        assert contribution == pytest.approx(value, abs=1e-9)


def test_summarize_uses_actual_price_as_denominator():
    result = summarize(pd.Series([100.0, 50.0, 80.0]), pd.Series([110.0, 25.0, 80.0]))
    assert result["median_ape"] == 0.1
    assert result["mean_ape"] == 0.2
    assert result["within_10_percent"] == pytest.approx(2 / 3, abs=1e-4)


def test_geocode_falls_back_from_door_to_road():
    doors = pd.DataFrame(
        {
            "district": "測試區",
            "address": ["虛構路１巷２號", "虛構路１巷４號", "虛構路９號"],
            "x": [0.0, 10.0, 100.0],
            "y": [0.0, 10.0, 100.0],
        }
    )
    for column, make_key in [("door", door_key), ("lane", lane_key), ("road", road_key)]:
        doors[column] = doors["address"].map(make_key)
    sales = pd.DataFrame(
        {
            "sale_id": list("abcd"),
            "district": "測試區",
            "address": ["虛構路1巷2號三樓", "虛構路1巷8號", "虛構路77號", "不存在路1號"],
        }
    )
    result = geocode.match(sales, doors).set_index("sale_id")
    assert result["match_level"].to_dict() == dict(
        zip("abcd", ["exact", "lane", "road", "failed"], strict=True)
    )
    assert result.loc["b", "x"] == 5.0


def read_processed(folder: str, name: str) -> list | dict:
    path = config.PROCESSED_DIR / folder / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def read_document(name: str) -> str:
    return (config.PROJECT_ROOT / "docs" / name).read_text(encoding="utf-8")


def test_cleaning_log_matches_geocoding_and_model_sample():
    document = read_document("cleaning_log.md")
    for row in read_processed("lvr", "geocode_levels"):
        assert f"| `{row['level']}` | {row['sales']:,} | {row['share']:.2%} |" in document
    for step in read_processed("model", "sample_steps")[1:]:
        cells = f"| {step['step']} | {step['before']:,} | {step['removed']:,} | {step['after']:,} |"
        assert cells in document, f"建模樣本缺少或不符：{cells}"


def score_cells(row: dict) -> str:
    keys = ["median_ape", "mean_ape", "within_10_percent"]
    return " | ".join(f"{row[key]:.2%}" for key in keys)


def test_model_card_matches_output():
    """docs/model_card.md 的數字要和程式輸出相同，重訓後忘了改文件會在這裡失敗。"""
    document = read_document("model_card.md")
    periods = {"valid": "驗證", "test": "測試"}
    for row in read_processed("model", "metrics"):
        cells = f"| {periods[row['period']]} | {MODEL_LABELS[row['model']]} | {score_cells(row)} |"
        assert cells in document, cells
    for row in read_processed("model", "alternatives"):
        assert f"| {row['label']} | {score_cells(row)} |" in document, row["label"]
    for row in read_processed("model", "shap_importance"):
        assert f"| {row['label']} | {row['mean_change']:.2%} |" in document, row["label"]
    for name, key in [("metrics_by_district", "district"), ("metrics_by_home_type", "home_type")]:
        scores = pd.DataFrame(read_processed("model", name))
        for value, rows in scores.groupby(key):
            errors = rows.set_index("model").loc[list(MODEL_LABELS), "median_ape"]
            cells = " | ".join(f"{error:.2%}" for error in errors)
            assert f"| {value} | {rows['sales'].iloc[0]:,} | {cells} |" in document, value
    for row in read_processed("model", "tuning"):
        cells = f"| {row['num_leaves']} | {row['min_data_in_leaf']} | {row['rounds']:,} |"
        assert f"{cells} {row['median_ape']:.2%} |" in document, cells


def test_model_files_have_no_address_or_coordinates():
    for path in (config.PROCESSED_DIR / "model").glob("*.json"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"address|sale_id|[\d０-９]號|12[12]\.\d{4,}", text), path.name
