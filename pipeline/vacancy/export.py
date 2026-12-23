"""執行 pipeline/sql/ 的空屋之城查詢，檢查結果後輸出成網站用的 JSON。

執行方式：uv run python -m pipeline.vacancy.export
查詢還沒寫的會跳過；結果不符合規格的會說明哪裡不對，而且不會輸出。
"""

import json
import sys
from collections.abc import Callable

import duckdb
import pandas as pd

from pipeline import config
from pipeline.vacancy.build import AGE_ESTIMATE_TOLERANCE, TRUNCATED_RATE_PERIODS

INPUT_DIR = config.INTERIM_DIR / "vacancy"
OUTPUT_DIR = config.PROCESSED_DIR / "vacancy"
TABLES = ["district", "city", "age", "area"]

DISTRICT_COUNT = sum(config.CITIES[key].district_count for key in config.VACANCY_CITIES)
# 全國加上各縣市
REGION_COUNT = len(config.VACANCY_CITIES) + 1
# 占比四捨五入到小數第一位時，每列最多差 0.05
SHARE_ROUNDING = 0.05


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def check_share(table: pd.DataFrame, column: str) -> None:
    groups = table.groupby("city")[column]
    totals = groups.sum()
    require(
        ((totals - 100).abs() <= groups.size() * SHARE_ROUNDING).all(),
        f"{column} 每個 city 加總應為 100，實際是 {totals.round(2).to_dict()}",
    )


def check_area(table: pd.DataFrame) -> None:
    require(len(table) == REGION_COUNT * 5, f"應有 {REGION_COUNT * 5} 列，實際 {len(table)} 列")


def check_latest(table: pd.DataFrame) -> None:
    require(len(table) == DISTRICT_COUNT, f"應有 {DISTRICT_COUNT} 列，實際 {len(table)} 列")
    require((table["period"] == config.VACANCY_LATEST_PERIOD).all(), "只能有最新一期")
    check_share(table, "city_share")
    for column in ["windows_total", "windows_dark"]:
        require((table[column] % 1 == 0).all(), f"{column} 要是整數")
    require((table["windows_dark"] <= table["windows_total"]).all(), "暗窗不能比總窗數多")
    for windows, homes in [("windows_total", "housing_stock"), ("windows_dark", "low_use_homes")]:
        gap = (table[windows] * config.HOMES_PER_WINDOW - table[homes]).abs().max()
        require(gap <= config.HOMES_PER_WINDOW / 2, f"{windows} 和 {homes} 差太多，檢查捨入方式")


def check_trend(table: pd.DataFrame) -> None:
    expected = len(config.VACANCY_PERIODS) * REGION_COUNT
    require(len(table) == expected, f"應有 {expected} 列，實際 {len(table)} 列")
    # 第一年沒有前一年可以比，上下半年各一列
    missing = table["rate_change"].isna().sum()
    require(
        missing == REGION_COUNT * 2, f"rate_change 應有 {REGION_COUNT * 2} 個空值，實際 {missing}"
    )
    rates = table.set_index(["city", "year", "half"])["low_use_rate"]
    for row in table.dropna(subset="rate_change").itertuples():
        difference = (
            rates[(row.city, row.year, row.half)] - rates[(row.city, row.year - 1, row.half)]
        )
        require(
            abs(difference - row.rate_change) < 0.011,
            f"{row.city} {row.period} 的 rate_change 不是和前一年的同一個半年比",
        )


def check_age(table: pd.DataFrame) -> None:
    require(len(table) == REGION_COUNT * 7, f"應有 {REGION_COUNT * 7} 列，實際 {len(table)} 列")
    check_share(table, "estimated_share")
    check_share(table, "stock_share")
    cities = pd.read_parquet(INPUT_DIR / "city.parquet")
    latest = cities[cities["period"] == config.VACANCY_LATEST_PERIOD].set_index("city")
    gap = table.groupby("city")["estimated_homes"].sum() / latest["low_use_homes"] - 1
    require(gap.abs().max() <= AGE_ESTIMATE_TOLERANCE, "估算宅數加總和官方宅數差太多")


# 查詢名稱：（必要欄位，檢查函式）。檔名是 pipeline/sql/vacancy_<名稱>.sql
QUERIES: dict[str, tuple[list[str], Callable[[pd.DataFrame], None]]] = {
    "area": (["city", "group_order", "group_name", "low_use_rate"], check_area),
    "latest": (
        [
            "city",
            "district",
            "period",
            "low_use_homes",
            "low_use_rate",
            "housing_stock",
            "city_share",
            "windows_total",
            "windows_dark",
        ],
        check_latest,
    ),
    "trend": (
        ["city", "period", "year", "half", "low_use_homes", "low_use_rate", "rate_change"],
        check_trend,
    ),
    "age": (
        [
            "city",
            "group_order",
            "group_name",
            "low_use_rate",
            "estimated_homes",
            "estimated_share",
            "stock_share",
        ],
        check_age,
    ),
}


def validate(name: str, table: pd.DataFrame) -> None:
    columns, check_function = QUERIES[name]
    missing = [column for column in columns if column not in table.columns]
    require(not missing, f"缺少欄位：{', '.join(missing)}")
    check_function(table)


def connect() -> duckdb.DuckDBPyConnection:
    """把整理好的 Parquet 註冊成表，查詢裡可以直接用 district、city、age、area。"""
    connection = duckdb.connect()
    for table in TABLES:
        path = (INPUT_DIR / f"{table}.parquet").as_posix()
        connection.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{path}')")
    return connection


def write_json(name: str, content: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / f"{name}.json").write_text(content + "\n", encoding="utf-8")


def write_meta() -> None:
    """網站文字會用到的設定值，讓前端不用自己寫死。"""
    meta = {
        "latest_period": config.VACANCY_LATEST_PERIOD,
        "first_period": config.VACANCY_PERIODS[0],
        "homes_per_window": config.HOMES_PER_WINDOW,
        "low_use_kwh": config.LOW_USE_KWH,
        "cities": [config.CITIES[key].name for key in config.VACANCY_CITIES],
        "recomputed_periods": TRUNCATED_RATE_PERIODS,
        "sources": config.VACANCY_SOURCES,
    }
    write_json("meta", json.dumps(meta, ensure_ascii=False, indent=1))


def main() -> int:
    write_meta()
    connection = connect()
    failed = 0
    for name, (columns, _) in QUERIES.items():
        sql_path = config.SQL_DIR / f"vacancy_{name}.sql"
        if not sql_path.exists():
            print(f"○ {sql_path.name}：還沒寫")
            continue
        try:
            table = connection.execute(sql_path.read_text(encoding="utf-8")).df()
            validate(name, table)
        except (duckdb.Error, ValueError) as error:
            print(f"✗ {sql_path.name}：{error}")
            failed += 1
            continue
        write_json(name, table[columns].to_json(orient="records", force_ascii=False, indent=1))
        print(f"✓ {sql_path.name}：{len(table)} 列，已輸出 {name}.json")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
