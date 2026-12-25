"""空屋之城資料整理的測試。數字與地名皆為虛構。"""

import json

import pandas as pd
import pytest

from pipeline import config, query_runner
from pipeline.vacancy import build, export, sources


def test_period_to_quarter():
    assert sources.period_to_quarter("114H2") == "114Q4"
    assert sources.period_to_quarter("109H1") == "109Q2"


def test_parse_rate_rows_takes_latest_period():
    page_text = "表6 標題\n全國 1.0 2.0 3.0 4.0 5.0 6.0\n新北市 1.1 2.1 3.1 4.1 5.1 6.1\n" + (
        "臺北市 1.2 2.2 3.2 4.2 5.2 6.2\n"
    )
    rates = sources.parse_rate_rows(page_text, ["小", "大"])
    taipei = rates[rates["city"] == "臺北市"]
    assert taipei["low_use_rate"].tolist() == [3.2, 6.2]
    assert taipei["group_order"].tolist() == [1, 2]


def test_parse_rate_rows_stops_when_columns_do_not_match():
    with pytest.raises(ValueError, match="應為"):
        sources.parse_rate_rows("全國 1.0 2.0 3.0", ["小", "大"])


def make_rates(period, rate):
    return pd.DataFrame(
        {
            "city": ["測試市"],
            "district": ["測試區"],
            "period": [period],
            "low_use_homes": [495],
            "housing_stock": [10_000],
            "low_use_rate": [rate],
        }
    )


def test_fix_rates_keeps_correct_rate():
    fixed = build.fix_rates(make_rates("114H2", 4.95), "測試")
    assert fixed["low_use_rate"].item() == 4.95
    assert not fixed["rate_corrected"].item()


def test_fix_rates_corrects_verified_period():
    fixed = build.fix_rates(make_rates("112H2", 4.0), "測試")
    assert fixed["low_use_rate"].item() == 4.95
    assert fixed["published_rate"].item() == 4.0
    assert fixed["rate_corrected"].item()


def test_fix_rates_stops_on_unverified_difference():
    with pytest.raises(ValueError, match="對帳失敗"):
        build.fix_rates(make_rates("114H2", 4.0), "測試")


def make_trend(shift):
    """shift 是 rate_change 比較的期數：2 是同一個半年，1 是上一期。"""
    rows = []
    for city in ["甲", "乙", "丙"]:
        for index, period in enumerate(config.VACANCY_PERIODS):
            rows.append({"city": city, "period": period, "low_use_rate": 5 + index**2 / 100})
    table = pd.DataFrame(rows)
    table["year"] = table["period"].str[:3].astype(int)
    table["half"] = table["period"].str[-1].astype(int)
    table["low_use_homes"] = 100
    table["rate_change"] = table.groupby("city")["low_use_rate"].diff(shift)
    return table


def test_trend_accepts_same_half_comparison():
    query_runner.validate(export.QUERIES, "trend", make_trend(shift=2))


def test_trend_rejects_previous_period_comparison():
    with pytest.raises(ValueError, match="rate_change"):
        query_runner.validate(export.QUERIES, "trend", make_trend(shift=1))


def test_validate_reports_missing_columns():
    with pytest.raises(ValueError, match="缺少欄位"):
        query_runner.validate(export.QUERIES, "area", pd.DataFrame({"city": []}))


def test_boundary_output_has_every_district():
    path = config.PROCESSED_DIR / "vacancy" / "districts.geojson"
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    cities = [feature["properties"]["city"] for feature in features]
    for key in config.VACANCY_CITIES:
        city = config.CITIES[key]
        assert cities.count(city.name) == city.district_count


def test_check_share_allows_rounding_only():
    rounded = pd.DataFrame({"city": ["甲"] * 3, "share": [33.4, 33.4, 33.3]})
    export.check_share(rounded, "share")
    with pytest.raises(ValueError, match="加總應為 100"):
        export.check_share(pd.DataFrame({"city": ["甲"] * 2, "share": [60.0, 30.0]}), "share")


def test_site_files_match_official_city_totals():
    """網站檔案的各區加總、全市數字與屋齡估算要互相對得起來。"""
    folder = config.PROCESSED_DIR / "vacancy"
    tables = {
        name: pd.read_json(folder / f"{name}.json") for name in ["latest", "trend", "age", "area"]
    }
    trend = tables["trend"]
    official = trend[trend["period"] == config.VACANCY_LATEST_PERIOD].set_index("city")

    totals = tables["latest"].groupby("city")["low_use_homes"].sum()
    assert (totals == official.loc[totals.index, "low_use_homes"]).all()

    estimated = tables["age"].groupby("city")["estimated_homes"].sum()
    assert (estimated / official["low_use_homes"] - 1).abs().max() < 0.005

    export.check_latest(tables["latest"])
    export.check_trend(trend)
    export.check_area(tables["area"])
