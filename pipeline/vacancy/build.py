"""空屋之城的資料整理：讀原始檔、對帳、存成 Parquet。對不上就停下來。

執行方式：uv run python -m pipeline.vacancy.build
輸出在 data/interim/vacancy/，之後由 pipeline/sql/ 的查詢彙整成網站用的檔案。
"""

import pandas as pd

from pipeline import config
from pipeline.vacancy import sources

OUTPUT_DIR = config.INTERIM_DIR / "vacancy"
CITY_TOTAL = "全區"

# 官網 CSV 的比率小數被截掉的期別，以及單筆誤植的行政區。
# 都已和官方簡冊（114 年 7 月出刊）核對，見 docs/cleaning_log.md
TRUNCATED_RATE_PERIODS = ["112H2"]
WRONG_RATE_DISTRICTS = [("113H1", "三芝區")]
# 屋齡別估算宅數加總與官方宅數容許的相對差距
AGE_ESTIMATE_TOLERANCE = 0.005


def check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"對帳失敗：{message}")


def add_stock(low_use: pd.DataFrame, stock: pd.DataFrame) -> pd.DataFrame:
    """併入同期的房屋稅籍住宅數，也就是比率的分母。"""
    low_use = low_use.assign(quarter=low_use["period"].map(sources.period_to_quarter))
    merged = low_use.merge(
        stock[["quarter", "city", "district", "housing_stock"]],
        on=["quarter", "city", "district"],
        how="left",
        validate="one_to_one",
    )
    check(merged["housing_stock"].notna().all(), "有行政區找不到房屋稅籍住宅數")
    merged["year"] = merged["period"].str[:3].astype(int)
    merged["half"] = merged["period"].str[-1].astype(int)
    return merged.astype({"housing_stock": "int64"})


def check_districts(districts: pd.DataFrame, official: pd.DataFrame, cities: pd.DataFrame) -> None:
    """三種對帳：行政區數、各區加總等於全市、全市等於全國檔裡的數字。"""
    for key in config.VACANCY_CITIES:
        city = config.CITIES[key]
        for period in config.VACANCY_PERIODS:
            label = f"{city.name} {period}"
            in_period = (districts["city"] == city.name) & (districts["period"] == period)
            rows = districts[in_period]
            check(len(rows) == city.district_count, f"{label} 有 {len(rows)} 區")

            total = pick(official, city.name, period)
            nationwide_file = pick(cities, city.name, period)
            difference = rows["low_use_homes"].sum() - total["low_use_homes"]
            check(difference == 0, f"{label} 各區加總與官方全市差 {difference} 宅")
            check(
                total["low_use_homes"] == nationwide_file["low_use_homes"],
                f"{label} 縣市檔與全國檔的宅數不同",
            )


def pick(table: pd.DataFrame, city: str, period: str) -> pd.Series:
    return table[(table["city"] == city) & (table["period"] == period)].squeeze()


def fix_rates(table: pd.DataFrame, label: str) -> pd.DataFrame:
    """用宅數除以住宅存量重算比率，和公布值比對。

    官網 CSV 有少數比率是錯的，已用官方簡冊逐區查證，改用重算值並留下標記。
    出現沒有查證過的差異就停下來。
    """
    recomputed = table["low_use_homes"] / table["housing_stock"] * 100
    # 公布的比率四捨五入到小數第二位，宅數四捨五入到整數，兩者合計容許的誤差
    tolerance = 0.005 + 0.5 / table["housing_stock"] * 100 + 1e-9
    differs = (recomputed - table["low_use_rate"]).abs() > tolerance

    district = table["district"]
    known = table["period"].isin(TRUNCATED_RATE_PERIODS)
    for period, name in WRONG_RATE_DISTRICTS:
        known = known | ((table["period"] == period) & (district == name))
    unknown = table[differs & ~known]
    check(
        unknown.empty,
        f"{label}有 {len(unknown)} 筆比率和重算值不符：\n{unknown.to_string(index=False)}",
    )

    print(f"{label}：{len(table)} 筆比率，{differs.sum()} 筆改用重算值")
    return table.assign(
        published_rate=table["low_use_rate"],
        low_use_rate=table["low_use_rate"].where(~differs, recomputed.round(2)),
        rate_corrected=differs,
    )


def add_age_stock(age_rates: pd.DataFrame, stock: pd.DataFrame) -> pd.DataFrame:
    """屋齡別比率併入同期、同屋齡的住宅存量。"""
    quarter = sources.period_to_quarter(config.VACANCY_LATEST_PERIOD)
    totals = stock[(stock["quarter"] == quarter) & (stock["district"] == "")]
    long = totals.drop(columns="housing_stock").melt(
        id_vars="city",
        value_vars=list(sources.AGE_GROUPS),
        var_name="group_name",
        value_name="housing_stock",
    )
    return age_rates.merge(long, on=["city", "group_name"], validate="one_to_one")


def check_age_estimate(age: pd.DataFrame, cities: pd.DataFrame) -> None:
    """屋齡別估算宅數加總，要接近官方宅數。"""
    estimate = (age["housing_stock"] * age["low_use_rate"] / 100).groupby(age["city"]).sum()
    for city, homes in estimate.items():
        official = pick(cities, city, config.VACANCY_LATEST_PERIOD)["low_use_homes"]
        gap = homes / official - 1
        print(f"屋齡別估算 {city}：{homes:,.0f} 宅，官方 {official:,} 宅，差 {gap:+.2%}")
        check(abs(gap) <= AGE_ESTIMATE_TOLERANCE, f"{city} 屋齡別估算差 {gap:+.2%}")


def main() -> None:
    raw_districts = sources.read_districts()
    cities = sources.read_cities()
    stock = sources.read_stock()
    age_rates, area_rates = sources.read_booklet_rates()

    is_total = raw_districts["district"] == CITY_TOTAL
    official = raw_districts[is_total]
    districts = add_stock(raw_districts[~is_total], stock)
    check_districts(districts, official, cities)
    print(f"各區加總與官方全市：{len(official)} 組全部相同")
    districts = fix_rates(districts, "行政區")

    known_cities = [sources.NATIONWIDE, *sources.city_names()]
    cities = add_stock(cities[cities["city"].isin(known_cities)].assign(district=""), stock)
    cities = fix_rates(cities, "縣市與全國").drop(columns="district")

    age = add_age_stock(age_rates, stock)
    check_age_estimate(age, cities)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {"district": districts, "city": cities, "age": age, "area": area_rates}
    for name, table in outputs.items():
        table.to_parquet(OUTPUT_DIR / f"{name}.parquet", index=False)
        print(f"已輸出 {name}.parquet：{len(table)} 列，欄位 {', '.join(table.columns)}")


if __name__ == "__main__":
    main()
