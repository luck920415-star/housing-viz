"""執行 pipeline/sql/ 的實價登錄查詢，檢查結果後輸出 JSON。

執行方式：uv run python -m pipeline.lvr.export
每支查詢都用 pandas 從逐筆資料重算一次來核對，兩種寫法要得到同樣的數字。
輸出只有彙整結果，沒有門牌與逐筆交易。
"""

import json
import sys

import pandas as pd

from pipeline import config, query_runner
from pipeline.query_runner import require

INPUT_DIR = config.INTERIM_DIR / "lvr"
OUTPUT_DIR = config.PROCESSED_DIR / "lvr"
TABLES = ["sale"]

TYPE_COUNT = len(config.LVR_HOME_TYPES)
DISTRICT_COUNT = sum(config.CITIES[key].district_count for key in config.LVR_CITIES)
CITY_COUNT = len(config.LVR_CITIES)
# 四捨五入到小數第一位容許的誤差
ROUNDING = 0.051


def read_sales() -> pd.DataFrame:
    return pd.read_parquet(INPUT_DIR / "sale.parquet")


def recent_quarters(sales: pd.DataFrame, count: int) -> list[str]:
    return sorted(sales["sale_quarter"].unique())[-count:]


def compare(
    table: pd.DataFrame, expected: pd.Series, column: str, tolerance: float = ROUNDING
) -> None:
    """用同樣的分組欄位對齊後逐列比較，兩邊的空值也要一致。"""
    actual = table.set_index(expected.index.names)[column]
    require(set(actual.index) == set(expected.index), f"{column} 的分組和重算結果不同")
    expected = expected.reindex(actual.index)
    require((actual.isna() == expected.isna()).all(), f"{column} 的空值和重算結果不同")
    gap = (actual - expected).abs().max()
    require(pd.isna(gap) or gap <= tolerance, f"{column} 和重算結果最多差 {gap:.3f}")


def median_or_missing(groups) -> pd.Series:
    """筆數不到門檻的組別是空值。"""
    return groups.median().where(groups.size() >= config.LVR_MIN_GROUP_SIZE)


def check_quarterly(table: pd.DataFrame) -> None:
    sales = read_sales()
    quarters = sales["sale_quarter"].nunique()
    expected_rows = quarters * (TYPE_COUNT + 1) * CITY_COUNT
    require(len(table) == expected_rows, f"應有 {expected_rows} 列，實際 {len(table)} 列")
    everything = sales.assign(home_type="全部")
    groups = pd.concat([sales, everything]).groupby(["city", "home_type", "sale_quarter"])
    compare(table, groups.size(), "sale_count")
    medians = groups["unit_price"].median()
    compare(table, medians, "median_price")
    compare(table, groups["unit_price"].quantile(0.25), "lower_price")
    compare(table, groups["unit_price"].quantile(0.75), "upper_price")
    change = medians.groupby(level=["city", "home_type"]).pct_change(4) * 100
    compare(table, change, "yearly_change")
    partial = table.loc[table["is_partial"], "sale_quarter"].unique().tolist()
    require(partial == recent_quarters(sales, 1), "只有最後一季是申報未齊")


def check_district(table: pd.DataFrame) -> None:
    sales = read_sales()
    require(len(table) == DISTRICT_COUNT, f"應有 {DISTRICT_COUNT} 列，實際 {len(table)} 列")
    quarters = recent_quarters(sales, 8)
    keys = ["city", "district"]
    latest = sales[sales["sale_quarter"].isin(quarters[4:])]
    previous = sales[sales["sale_quarter"].isin(quarters[:4])]
    latest_price = latest.groupby(keys)["unit_price"].median()
    previous_price = previous.groupby(keys)["unit_price"].median()
    city_price = latest.groupby("city")["unit_price"].median()
    compare(table, latest.groupby(keys).size(), "sale_count")
    compare(table, previous.groupby(keys).size(), "previous_count")
    compare(table, latest_price, "median_price")
    compare(table, previous_price, "previous_price")
    compare(table, (latest_price / previous_price - 1) * 100, "change")
    compare(table, (latest_price.div(city_price, level="city") - 1) * 100, "gap_from_city")
    for column, rows in [("new_share", latest), ("previous_new_share", previous)]:
        known = rows.dropna(subset="age_years")
        is_new = (known["age_years"] < 5).groupby([known["city"], known["district"]])
        compare(table, is_new.mean() * 100, column)
    require((table["first_quarter"] == quarters[4]).all(), "期間不是最近四季")
    require((table["last_quarter"] == quarters[7]).all(), "期間不是最近四季")
    for _, rows in table.groupby("city"):
        require(rows["price_rank"].is_monotonic_increasing, "排名和順序不一致")
        require(rows["median_price"].is_monotonic_decreasing, "單價沒有由高到低")


def check_district_quarter(table: pd.DataFrame) -> None:
    sales = read_sales()
    expected_rows = DISTRICT_COUNT * TYPE_COUNT * sales["sale_quarter"].nunique()
    require(len(table) == expected_rows, f"應有 {expected_rows} 列，實際 {len(table)} 列")
    require(table["sale_count"].sum() == len(sales), "筆數加總和逐筆資料不同")
    groups = sales.groupby(["city", "district", "home_type", "sale_quarter"])["unit_price"]
    compare(table[table["sale_count"] > 0], median_or_missing(groups), "median_price")
    require(table.loc[table["sale_count"] == 0, "median_price"].isna().all(), "沒有成交卻有單價")


def check_age(table: pd.DataFrame) -> None:
    sales = read_sales()
    in_period = sales["sale_quarter"].isin(recent_quarters(sales, 4))
    known = sales[in_period & sales["age_years"].notna()]
    edges = [0, 5, 10, 20, 30, 40, 50, float("inf")]
    group_order = pd.cut(known["age_years"], edges, right=False, labels=range(1, 8)).astype(int)
    groups = known.assign(group_order=group_order).groupby(["city", "home_type", "group_order"])
    compare(table, groups.size(), "sale_count")
    compare(table, median_or_missing(groups["unit_price"]), "median_price")
    totals = table.groupby(["city", "home_type"])["type_share"].sum()
    require(((totals - 100).abs() <= 7 * ROUNDING).all(), "type_share 各型態加總應為 100")


def complete_sales() -> pd.DataFrame:
    """申報較完整的最近四季，不含最後一季，也不含沒有完工日期的交易。"""
    sales = read_sales()
    quarters = recent_quarters(sales, 5)[:4]
    return sales[sales["sale_quarter"].isin(quarters) & sales["age_years"].notna()]


def check_age_relative(table: pd.DataFrame) -> None:
    sales = complete_sales()
    typical = sales.groupby(["city", "district", "home_type"])["unit_price"].transform("median")
    edges = [0, 5, 10, 20, 30, 40, 50, float("inf")]
    group_order = pd.cut(sales["age_years"], edges, right=False, labels=range(1, 8)).astype(int)
    groups = sales.assign(group_order=group_order, ratio=sales["unit_price"] / typical).groupby(
        ["city", "home_type", "group_order"]
    )
    compare(table, groups.size(), "sale_count")
    compare(table, median_or_missing(groups["unit_price"]), "median_price")
    compare(table, median_or_missing(groups["ratio"]), "median_ratio", tolerance=0.00051)


def check_age_district(table: pd.DataFrame) -> None:
    require(len(table) == DISTRICT_COUNT, f"應有 {DISTRICT_COUNT} 列，實際 {len(table)} 列")
    sales = complete_sales()
    apartments = sales[(sales["home_type"] == "公寓") & (sales["age_years"] >= 40)]
    prices = {}
    for name, rows in [
        ("younger", apartments[apartments["age_years"] < 50]),
        ("older", apartments[apartments["age_years"] >= 50]),
    ]:
        groups = rows.groupby(["city", "district"])["unit_price"]
        prices[name] = median_or_missing(groups)
        compare(table, groups.size(), f"{name}_count")
        compare(table, prices[name], f"{name}_price")
    compare(table, (prices["older"] / prices["younger"] - 1) * 100, "gap_percent")


def check_addition(table: pd.DataFrame) -> None:
    sales = read_sales()
    sales = sales[sales["sale_quarter"] >= "109Q3"]
    expected_rows = CITY_COUNT * TYPE_COUNT * 4
    require(len(table) == expected_rows, f"應有 {expected_rows} 列，實際 {len(table)} 列")
    keys = ["city", "district", "home_type", "sale_year"]
    plain = sales[~sales["has_addition"]].groupby(keys)["unit_price"]
    baseline = median_or_missing(plain).rename("base_price")
    compared = sales.join(baseline, on=keys)
    compared["gap"] = (compared["unit_price"] / compared["base_price"] - 1) * 100
    type_counts = sales.groupby(["city", "home_type"]).size()
    names = {
        "陽台外推": "has_balcony_addition",
        "夾層": "has_mezzanine",
        "頂樓加蓋": "has_rooftop_addition",
        "其他增建": "has_other_addition",
    }
    for name, column in names.items():
        groups = compared[compared[column]].groupby(["city", "home_type"])
        rows = table[table["addition"] == name]
        compare(rows, groups.size(), "sale_count")
        compare(rows, groups.size() / type_counts * 100, "type_share")
        compare(rows, groups["base_price"].count(), "compared_count")
        compare(rows, median_or_missing(groups["gap"]), "price_gap")


def check_filing_lag(table: pd.DataFrame) -> None:
    sales = read_sales()
    require(len(table) == sales["sale_quarter"].nunique() * CITY_COUNT, "每一季應該各有一列")
    require(table["sale_count"].sum() == len(sales), "筆數加總和逐筆資料不同")
    columns = ["same_quarter", "one_later", "two_later", "three_or_more_later"]
    totals = table[columns].sum(axis=1)
    require(((totals - 100).abs() <= 4 * ROUNDING).all(), "各欄加總應為 100")
    require(table["observed_lag"].min() >= 1, "最後一季之後至少要有一季的季檔")
    require(table["two_later"].isna().sum() == (table["observed_lag"] < 2).sum(), "空值不對")


QUERIES: query_runner.Queries = {
    "quarterly": (
        [
            "city",
            "sale_quarter",
            "home_type",
            "sale_count",
            "median_price",
            "lower_price",
            "upper_price",
            "yearly_change",
            "is_partial",
        ],
        check_quarterly,
    ),
    "district": (
        [
            "city",
            "district",
            "first_quarter",
            "last_quarter",
            "sale_count",
            "previous_count",
            "median_price",
            "previous_price",
            "change",
            "gap_from_city",
            "new_share",
            "previous_new_share",
            "price_rank",
        ],
        check_district,
    ),
    "district_quarter": (
        ["city", "district", "home_type", "sale_quarter", "sale_count", "median_price"],
        check_district_quarter,
    ),
    "age": (
        [
            "city",
            "home_type",
            "group_order",
            "group_name",
            "sale_count",
            "type_share",
            "median_price",
        ],
        check_age,
    ),
    "age_relative": (
        [
            "city",
            "home_type",
            "group_order",
            "group_name",
            "sale_count",
            "median_price",
            "median_ratio",
        ],
        check_age_relative,
    ),
    "age_district": (
        [
            "city",
            "district",
            "younger_count",
            "older_count",
            "younger_price",
            "older_price",
            "gap_percent",
        ],
        check_age_district,
    ),
    "addition": (
        [
            "city",
            "home_type",
            "group_order",
            "addition",
            "sale_count",
            "type_share",
            "price_gap",
            "compared_count",
        ],
        check_addition,
    ),
    "filing_lag": (
        [
            "city",
            "sale_quarter",
            "sale_count",
            "observed_lag",
            "same_quarter",
            "one_later",
            "two_later",
            "three_or_more_later",
        ],
        check_filing_lag,
    ),
}


def write_meta() -> None:
    sales = read_sales()
    quarters = sorted(sales["sale_quarter"].unique())
    meta = {
        "sale_count": len(sales),
        "first_quarter": quarters[0],
        "last_quarter": quarters[-1],
        "min_group_size": config.LVR_MIN_GROUP_SIZE,
        "complete_quarters": [quarters[-5], quarters[-2]],
        "cities": [config.CITIES[key].name for key in config.LVR_CITIES],
        "sources": [config.LVR_SOURCE],
    }
    content = json.dumps(meta, ensure_ascii=False, indent=1)
    query_runner.write_json(OUTPUT_DIR, "meta", content)


def main() -> int:
    write_meta()
    connection = query_runner.connect(INPUT_DIR, TABLES)
    failed = query_runner.run_queries("lvr", QUERIES, connection, OUTPUT_DIR)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
