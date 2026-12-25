"""實價登錄的整理：讀季檔、篩選、重算單價，存成 Parquet，並輸出每道篩選的筆數。

執行方式：uv run python -m pipeline.lvr.build
data/interim/lvr/sale.parquet 有完整門牌，只留在本機，不進 git 也不給前端。
"""

import json

import pandas as pd

from pipeline import config
from pipeline.lvr import clean, read

OUTPUT_DIR = config.INTERIM_DIR / "lvr"
PROCESSED_DIR = config.PROCESSED_DIR / "lvr"

OUTPUT_COLUMNS = [
    "sale_id",
    "city",
    "district",
    "address",
    "sale_date",
    "sale_year",
    "sale_quarter",
    "file_season",
    "filing_lag",
    "home_type",
    "is_type_from_floors",
    "main_use",
    "floor",
    "total_floors",
    "is_ground_floor",
    "built_date",
    "age_years",
    "rooms",
    "living_rooms",
    "bathrooms",
    "has_elevator",
    "has_management",
    "has_parking",
    "area_ping",
    "home_price_wan",
    "unit_price",
    "is_price_outlier",
    "is_tiny_area",
    "has_addition",
    *config.LVR_ADDITION_PATTERNS,
    *config.LVR_NOTE_FLAGS,
    "note",
]


def check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"檢查失敗：{message}")


def check_sales(sales: pd.DataFrame) -> None:
    """清理後的資料一定要符合的條件，不符合就停下來。"""
    check(sales["sale_id"].is_unique, "編號有重複")
    for key in config.LVR_CITIES:
        city = config.CITIES[key]
        count = sales.loc[sales["city"] == city.name, "district"].nunique()
        check(count == city.district_count, f"{city.name}只有 {count} 個行政區")
    check((sales["area_ping"] > 0).all(), "有面積小於等於 0 的交易")
    check((sales["unit_price"] > 0).all(), "有單價小於等於 0 的交易")
    check((sales["age_years"].dropna() >= 0).all(), "有屋齡是負的交易")
    check((sales["filing_lag"] >= 0).all(), "有季檔早於交易日期的交易")


def count_special(table: pd.DataFrame) -> pd.DataFrame:
    """各類特殊交易的筆數。一筆可能符合好幾類，加總會大於排除的筆數。"""
    counts = clean.special_matches(table).sum()
    return counts.rename_axis("category").reset_index(name="matched")


def write_json(name: str, table: pd.DataFrame) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    content = json.dumps(
        json.loads(table.to_json(orient="records", force_ascii=False)),
        ensure_ascii=False,
        indent=1,
    )
    (PROCESSED_DIR / f"{name}.json").write_text(content + "\n", encoding="utf-8")


def main() -> None:
    raw = read.read_all()
    log = clean.apply_filters(raw)
    sales = clean.add_features(log.table)[OUTPUT_COLUMNS]
    sales = sales.sort_values(["sale_date", "sale_id"]).reset_index(drop=True)
    check_sales(sales)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sales.to_parquet(OUTPUT_DIR / "sale.parquet", index=False)

    steps = log.to_frame()
    special = count_special(log.before("不是特殊交易"))
    write_json("cleaning_steps", steps)
    write_json("cleaning_special", special)

    print(steps.to_string(index=False))
    print("\n特殊交易各類筆數（可重複計算）")
    print(special.to_string(index=False))
    print("\n清理後各旗標的筆數")
    print(sales.select_dtypes("bool").sum().to_string())
    print("\n空值筆數")
    print(sales.isna().sum().loc[lambda count: count > 0].to_string())
    print(f"\n單價（萬元／坪）\n{sales['unit_price'].describe().round(1).to_string()}")


if __name__ == "__main__":
    main()
