"""實價登錄的篩選與衍生欄位。每道篩選都記錄剩下多少筆。

篩選條件由 Luke 決定，理由寫在 docs/cleaning_log.md，關鍵字與期間在 pipeline/config.py。
"""

import numpy as np
import pandas as pd

from pipeline import config

# 除了編號與備註，這些欄位都相同就視為同一筆交易重複申報
CONTENT_COLUMNS = [
    "city",
    "district",
    "address",
    "subject",
    "sale_date_text",
    "count_text",
    "floor_text",
    "total_floors_text",
    "building_type",
    "main_use",
    "built_date_text",
    "building_area",
    "main_area",
    "auxiliary_area",
    "balcony_area",
    "parking_area",
    "total_price",
    "parking_price",
    "rooms",
    "living_rooms",
    "bathrooms",
]


class CleaningLog:
    """依序套用篩選，記錄每一步的筆數。"""

    def __init__(self, table: pd.DataFrame):
        self.table = table
        self.steps = [{"step": "原始資料", "before": None, "removed": None, "after": len(table)}]
        self.snapshots: dict[str, pd.DataFrame] = {}

    def before(self, step: str) -> pd.DataFrame:
        """某一道篩選之前的資料，用來細看被排除的是哪些交易。"""
        return self.snapshots[step]

    def keep(self, step: str, condition: pd.Series) -> None:
        self.snapshots[step] = self.table
        before = len(self.table)
        self.table = self.table[condition.fillna(False).astype(bool)]
        after = len(self.table)
        self.steps.append(
            {"step": step, "before": before, "removed": before - after, "after": after}
        )

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.steps).astype({"before": "Int64", "removed": "Int64"})


def is_studio_type(table: pd.DataFrame) -> pd.Series:
    """109 年第 3 季以前才有的「套房(1房1廳1衛)」。"""
    return table["building_type"].str.startswith(config.LVR_STUDIO_TYPE, na=False)


def home_type(table: pd.DataFrame) -> pd.Series:
    """「住宅大樓(11層含以上有電梯)」取出括號前的名稱，套房依總樓層歸類，其他型態是空值。"""
    name = table["building_type"].str.partition("(")[0]
    result = name.where(name.isin(config.LVR_HOME_TYPES))
    studio = is_studio_type(table)
    for type_name, (lowest, highest) in config.LVR_STUDIO_FLOOR_RULES.items():
        in_range = table["total_floors"].between(lowest, highest).fillna(False)
        result = result.mask(studio & in_range, type_name)
    return result


def is_presale(table: pd.DataFrame) -> pd.Series:
    """備註寫明是預售或分件登記，或成交日早於完工日。沒有完工日的只能看備註。"""
    noted = table["note"].str.contains(config.LVR_PRESALE_PATTERN)
    before_completion = table["sale_date"] < table["built_date"]
    return noted | before_completion


def special_matches(table: pd.DataFrame) -> pd.DataFrame:
    """每一類特殊交易一欄，值是備註有沒有符合。"""
    return pd.DataFrame(
        {
            name: table["note"].str.contains(pattern)
            for name, pattern in config.LVR_SPECIAL_PATTERNS.items()
        }
    )


def has_clear_parking(table: pd.DataFrame) -> pd.Series:
    """沒有車位，或車位的價格與面積都有填，才算得出不含車位的單價。"""
    has_parking = table["subject"].str.contains("車位")
    both_known = (table["parking_area"] > 0) & (table["parking_price"] > 0)
    neither = (table["parking_area"] == 0) & (table["parking_price"] == 0)
    return both_known.where(has_parking, neither)


def is_single_floor(table: pd.DataFrame) -> pd.Series:
    """只有一個地上樓層。地下室、多個樓層與看不懂的樓層都不算。"""
    return table["floors"].map(lambda floors: len(floors) == 1 and floors[0] > 0)


def apply_filters(table: pd.DataFrame) -> CleaningLog:
    log = CleaningLog(table)
    log.keep("編號不重複", ~log.table["sale_id"].duplicated())
    log.keep("交易日期有效", log.table["sale_date"].notna())
    log.keep(
        "交易日期在分析期間內",
        log.table["sale_date"].between(config.LVR_FIRST_DATE, config.LVR_LAST_DATE),
    )
    log.keep("交易標的是房地", log.table["subject"].isin(config.LVR_SUBJECTS))
    log.keep("住宅大樓、華廈、公寓", home_type(log.table).notna())
    log.keep("不是預售屋或分件登記", ~is_presale(log.table))
    log.keep("只有一棟建物", log.table["building_count"] == 1)
    log.keep("不是特殊交易", ~special_matches(log.table).any(axis=1))
    log.keep("住家用或住商用", log.table["main_use"].isin(config.LVR_HOME_USES))
    log.keep("車位價格與面積分得開", has_clear_parking(log.table))
    log.keep("單一地上樓層", is_single_floor(log.table))
    log.keep("內容不重複", ~log.table.duplicated(CONTENT_COLUMNS))
    return log


def filing_lag(table: pd.DataFrame) -> pd.Series:
    """交易那一季到出現在季檔，中間隔了幾季。用來看最近一季申報齊了沒有。"""
    file_index = table["file_season"].map(
        lambda season: int(season[:3]) * 4 + int(season[-1]),
    )
    sale_index = (table["sale_date"].dt.year - 1911) * 4 + table["sale_date"].dt.quarter
    return (file_index - sale_index).astype(int)


def is_price_outlier(table: pd.DataFrame) -> pd.Series:
    """同區、同型態、同年的 log(單價) 離四分位數太遠。只加旗標，不排除。"""
    log_price = np.log(table["unit_price"])
    groups = log_price.groupby([table["district"], table["home_type"], table["sale_year"]])
    lower = groups.transform("quantile", 0.25)
    upper = groups.transform("quantile", 0.75)
    margin = config.LVR_OUTLIER_IQR * (upper - lower)
    return (log_price < lower - margin) | (log_price > upper + margin)


def add_features(table: pd.DataFrame) -> pd.DataFrame:
    """重算單價，加上之後分析與建模要用的欄位與旗標。"""
    table = table.copy()
    table["home_type"] = home_type(table)
    table["is_type_from_floors"] = is_studio_type(table)
    table["has_parking"] = table["subject"].str.contains("車位")
    table["floor"] = table["floors"].map(lambda floors: floors[0])
    table["is_ground_floor"] = table["floor"] == 1

    home_area = table["building_area"] - table["parking_area"]
    home_price = table["total_price"] - table["parking_price"]
    table["area_ping"] = home_area * config.SQM_TO_PING
    table["home_price_wan"] = home_price / 10_000
    table["unit_price"] = table["home_price_wan"] / table["area_ping"]

    age_days = (table["sale_date"] - table["built_date"]).dt.days
    table["age_years"] = age_days / 365.25

    table["sale_year"] = table["sale_date"].dt.year - 1911
    table["sale_quarter"] = (
        table["sale_year"].astype(str) + "Q" + table["sale_date"].dt.quarter.astype(str)
    )

    table["filing_lag"] = filing_lag(table)

    for column, pattern in (config.LVR_ADDITION_PATTERNS | config.LVR_NOTE_FLAGS).items():
        table[column] = table["note"].str.contains(pattern)
    table["has_addition"] = table[list(config.LVR_ADDITION_PATTERNS)].any(axis=1)
    table["is_price_outlier"] = is_price_outlier(table)
    table["is_tiny_area"] = table["area_ping"] < config.LVR_TINY_PING
    return table
