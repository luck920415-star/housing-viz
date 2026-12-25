"""用虛構小樣本測試實價登錄的清理，每一列的用意見 data/sample/README.md。"""

import json
import re

import pandas as pd
import pytest

from pipeline import config
from pipeline.lvr import build, clean, read

REMOVED = {
    "編號不重複": 0,
    "交易日期有效": 1,
    "交易日期在分析期間內": 2,
    "交易標的是房地": 1,
    "住宅大樓、華廈、公寓": 2,
    "不是預售屋或分件登記": 2,
    "只有一棟建物": 1,
    "不是特殊交易": 3,
    "住家用或住商用": 1,
    "車位價格與面積分得開": 3,
    "單一地上樓層": 3,
    "內容不重複": 1,
}


@pytest.fixture
def log(monkeypatch):
    monkeypatch.setattr(config, "RAW_DIR", config.SAMPLE_DIR)
    monkeypatch.setattr(config, "LVR_SEASONS", ["109S4"])
    return clean.apply_filters(read.read_all())


@pytest.fixture
def sales(log):
    table = clean.add_features(log.table)
    return table.set_index(table["sale_id"].str[-4:].astype(int))


def test_each_filter_removes_expected_rows(log):
    steps = log.to_frame().iloc[1:]
    assert dict(zip(steps["step"], steps["removed"], strict=True)) == REMOVED
    assert steps["after"].iloc[-1] == 20


def test_kept_rows(sales):
    assert sales.index.tolist() == [*range(1, 20), 39]
    build.check_sales(sales)


def test_unit_price_excludes_parking(sales):
    # (1762.5 − 250) 萬 ÷ (130 − 30) 平方公尺 ÷ 0.3025 = 50 萬元／坪
    assert sales.loc[13, "has_parking"]
    assert sales.loc[13, "area_ping"] == pytest.approx(30.25)
    assert sales.loc[13, "unit_price"] == pytest.approx(50)
    assert sales.loc[1, "unit_price"] == pytest.approx(50)


def test_studio_type_follows_total_floors(sales):
    assert sales.loc[17, "home_type"] == "住宅大樓"
    assert sales.loc[18, "home_type"] == "華廈"
    assert sales["is_type_from_floors"].sum() == 2


def test_flags_and_missing_values(sales):
    assert sales.loc[14, "is_ground_floor"]
    assert sales.loc[15, ["has_balcony_addition", "has_rooftop_addition"]].all()
    assert not sales.loc[15, "has_unspecified_addition"]
    assert sales.loc[16, "has_unspecified_addition"]
    assert not sales.loc[16, "has_other_addition"]
    assert sales["has_addition"].sum() == 2
    assert pd.isna(sales.loc[19, "age_years"])
    # 沒有填電梯不能當成沒有電梯
    assert pd.isna(sales.loc[17, "has_elevator"])
    assert not sales.loc[1, "has_elevator"]


def test_sale_quarter_uses_sale_date(sales):
    assert (sales["sale_quarter"] == "109Q4").all()
    assert (sales["filing_lag"] == 0).all()


@pytest.mark.parametrize(
    ("note", "expected"),
    [
        ("二等親買賣", True),
        ("具重建或重劃、都更等效益；", True),
        ("本件為持分房地交易", True),
        # 公設的持分說明與擔保條款不是特殊交易
        ("買賣價格含虛構段二小段1及2建號各持分1/2", False),
        ("賣方不負瑕疵擔保責任。", False),
        ("建案名稱:天母測試", False),
        ("含租約；其他增建；", False),
    ],
)
def test_special_patterns(note, expected):
    table = pd.DataFrame({"note": [note]})
    assert clean.special_matches(table).any(axis=1).item() is expected


def read_processed(name):
    path = config.PROCESSED_DIR / "lvr" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_processed_files_agree_with_cleaning_steps():
    steps = read_processed("cleaning_steps")
    for previous, step in zip(steps, steps[1:], strict=False):
        assert step["before"] == previous["after"]
        assert step["before"] - step["removed"] == step["after"]
    total = steps[-1]["after"]
    assert read_processed("meta")["sale_count"] == total
    quarterly = pd.DataFrame(read_processed("quarterly"))
    is_total = quarterly["home_type"] == "全部"
    assert quarterly.loc[is_total, "sale_count"].sum() == total
    assert quarterly.loc[~is_total, "sale_count"].sum() == total
    assert pd.DataFrame(read_processed("district_quarter"))["sale_count"].sum() == total
    assert pd.DataFrame(read_processed("filing_lag"))["sale_count"].sum() == total


def test_cleaning_log_document_matches_steps():
    """docs/cleaning_log.md 的筆數要和程式輸出相同，更新資料後忘了改文件會在這裡失敗。"""
    document = (config.PROJECT_ROOT / "docs" / "cleaning_log.md").read_text(encoding="utf-8")
    for step in read_processed("cleaning_steps")[1:]:
        cells = f"| {step['step']} | {step['before']:,} | {step['removed']:,} | {step['after']:,} |"
        assert cells in document, f"清理紀錄缺少或不符：{cells}"


def test_processed_files_have_no_address():
    for path in (config.PROCESSED_DIR / "lvr").glob("*.json"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"address|sale_id|[\d０-９]號", text), path.name


def test_district_quarter_hides_small_groups():
    table = pd.DataFrame(read_processed("district_quarter"))
    small = table["sale_count"] < config.LVR_MIN_GROUP_SIZE
    assert table.loc[small, "median_price"].isna().all()
    assert table.loc[~small, "median_price"].notna().all()
