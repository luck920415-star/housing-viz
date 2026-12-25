"""印出清理決策的依據：每個條件影響哪些交易、單價差多少。結論寫在 docs/cleaning_log.md。

執行方式：uv run python -m pipeline.lvr.review
"""

import pandas as pd

from pipeline import config
from pipeline.lvr import clean, read

GROUP = ["district", "home_type", "sale_year"]


def print_title(title: str) -> None:
    print(f"\n=== {title} ===")


def add_basics(table: pd.DataFrame) -> pd.DataFrame:
    """不管有沒有通過篩選都算單價，才能比較被排除的交易。"""
    area = (table["building_area"] - table["parking_area"]) * config.SQM_TO_PING
    price = (table["total_price"] - table["parking_price"]) / 10_000
    table = table.assign(
        home_type=clean.home_type(table),
        sale_year=table["sale_date"].dt.year - 1911,
        unit_price=price / area,
    )
    return table[(area > 0) & (price > 0)]


def compare_with_kept(
    log: clean.CleaningLog, step: str, label: pd.Series, kept: pd.DataFrame
) -> None:
    """和同區、同型態、同年的保留樣本中位數相比，各組差多少。"""
    baseline = kept.groupby(GROUP)["unit_price"].median().rename("base_price")
    table = add_basics(log.before(step)).join(baseline, on=GROUP)
    table["gap"] = (table["unit_price"] / table["base_price"] - 1) * 100
    groups = table.groupby(label.rename("group").reindex(table.index))
    print(groups["gap"].agg(["size", "median"]).round(1).to_string())


def review_presale(log: clean.CleaningLog) -> None:
    print_title("預售屋：備註與日期兩種判斷")
    table = log.before("不是預售屋或分件登記")
    noted = table["note"].str.contains(config.LVR_PRESALE_PATTERN).rename("備註")
    early = (table["sale_date"] < table["built_date"]).rename("成交早於完工")
    print(pd.crosstab(noted, early).to_string())


def review_parking(log: clean.CleaningLog, kept: pd.DataFrame) -> None:
    print_title("車位：各種填寫情形，單價和保留樣本的差距（%）")
    step = "車位價格與面積分得開"
    table = log.before(step)
    has_parking = table["subject"].str.contains("車位")
    has_area = table["parking_area"] > 0
    has_price = table["parking_price"] > 0
    label = pd.Series("沒有車位", index=table.index)
    label[has_parking & has_area & has_price] = "價格與面積都有"
    label[has_parking & has_area & ~has_price] = "只有面積"
    label[has_parking & ~has_area & has_price] = "只有價格"
    label[has_parking & ~has_area & ~has_price] = "都是 0"
    compare_with_kept(log, step, label, kept)
    removed = has_parking & ~clean.has_clear_parking(table)
    share = removed.sum() / has_parking.sum()
    print(f"含車位 {has_parking.sum():,} 筆，排除 {removed.sum():,} 筆（{share:.1%}）")
    by_type = removed[has_parking].groupby(clean.home_type(table)[has_parking]).mean()
    print("各型態含車位的交易被排除的比例")
    print((by_type * 100).round(1).to_string())


def review_use(log: clean.CleaningLog, kept: pd.DataFrame) -> None:
    print_title("登記用途：單價和保留樣本的差距（%）")
    step = "住家用或住商用"
    main_use = log.before(step)["main_use"].fillna("空白")
    common = main_use.value_counts().head(6).index
    compare_with_kept(log, step, main_use.where(main_use.isin(common), "其他用途"), kept)


def review_floors(log: clean.CleaningLog, kept: pd.DataFrame) -> None:
    print_title("樓層：單價和保留樣本的差距（%）")
    step = "單一地上樓層"

    def describe(floors: list[int]) -> str:
        if not floors:
            return "無法判讀"
        if len(floors) > 1:
            return "多個樓層"
        if floors[0] < 0:
            return "地下室"
        return "一樓" if floors[0] == 1 else "二樓以上"

    compare_with_kept(log, step, log.before(step)["floors"].map(describe), kept)


def review_studio(kept: pd.DataFrame) -> None:
    print_title("套房：用其他交易驗證總樓層歸類規則")
    others = kept[~kept["is_type_from_floors"] & kept["total_floors"].notna()]
    for type_name, (lowest, highest) in config.LVR_STUDIO_FLOOR_RULES.items():
        rows = others[others["total_floors"].between(lowest, highest)]
        matched = (rows["home_type"] == type_name).mean()
        print(f"總樓層 {lowest} 到 {highest}：{len(rows):,} 筆，{matched:.2%} 是{type_name}")
    print(f"歸類後加入 {kept['is_type_from_floors'].sum()} 筆")
    is_small = (kept["rooms"] == 1) & (kept["area_ping"] < 15)
    share = pd.DataFrame(
        {
            "加入套房": is_small.groupby(kept["sale_quarter"]).mean(),
            "不加套房": is_small[~kept["is_type_from_floors"]].groupby(kept["sale_quarter"]).mean(),
        }
    )
    print("一房且未滿 15 坪的比例（%），前六季")
    print((share * 100).round(1).head(6).to_string())


def review_unit_price(kept: pd.DataFrame) -> None:
    print_title("重算的單價和官方「單價元平方公尺」")
    official = pd.to_numeric(kept["official_unit_price"]) / config.SQM_TO_PING / 10_000
    gap = (kept["unit_price"] / official - 1).abs()
    print(f"差距在 0.1% 以內：{(gap <= 0.001).sum():,} 筆，超過：{(gap > 0.001).sum():,} 筆")
    print(f"超過的交易面積最大 {kept.loc[~(gap <= 0.001), 'area_ping'].max():.2f} 坪")


def review_missing(kept: pd.DataFrame) -> None:
    print_title("保留樣本的缺漏")
    no_date = kept["built_date"].isna()
    print(f"沒有完工日期：{no_date.sum():,} 筆（{no_date.mean():.1%}）")
    no_elevator = kept.loc[kept["has_elevator"].isna(), "sale_quarter"].value_counts().sort_index()
    print("沒有電梯資料的季別：", no_elevator.to_dict())
    unspecified = kept.loc[kept["has_unspecified_addition"], "sale_quarter"].value_counts()
    print("增建沒有分類的季別：", unspecified.sort_index().to_dict())
    print(f"房間數是 0：{(kept['rooms'] == 0).sum():,} 筆")
    print(f"未滿 {config.LVR_TINY_PING} 坪：{kept['is_tiny_area'].sum()} 筆")
    print(f"單價離群值旗標：{kept['is_price_outlier'].sum()} 筆")


def main() -> None:
    log = clean.apply_filters(read.read_all())
    kept = clean.add_features(log.table)
    review_presale(log)
    review_parking(log, kept)
    review_use(log, kept)
    review_floors(log, kept)
    review_studio(kept)
    review_unit_price(kept)
    review_missing(kept)


if __name__ == "__main__":
    main()
