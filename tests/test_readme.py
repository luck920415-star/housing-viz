"""README 與 Tableau 說明裡的數字、檔名要和資料檔相同。"""

import json
import re

from pipeline import config


def read_text(name: str) -> str:
    return (config.PROJECT_ROOT / name).read_text(encoding="utf-8")


def read_data(name: str) -> list | dict:
    return json.loads((config.PROCESSED_DIR / f"{name}.json").read_text(encoding="utf-8"))


def test_vacancy_numbers():
    readme = read_text("README.md")
    latest = config.VACANCY_LATEST_PERIOD
    cities = {row["city"]: row for row in read_data("vacancy/trend") if row["period"] == latest}
    for city in ["臺北市", "新北市"]:
        row = cities[city]
        assert f"{city}有 {row['low_use_homes']:,} 宅，比率 {row['low_use_rate']:.2f}%" in readme
    assert f"全國是 {cities['全國']['low_use_rate']:.2f}%" in readme

    districts = sorted(read_data("vacancy/latest"), key=lambda row: row["low_use_rate"])
    lowest, highest = districts[0], districts[-1]
    for label, row in [("最高的是", highest), ("最低的是", lowest)]:
        text = (
            f"{label}{row['district']} {row['low_use_rate']:.2f}%，有 {row['low_use_homes']:,} 宅"
        )
        assert text in readme
    # README 說比率最低的區宅數反而比較多
    assert lowest["low_use_homes"] > highest["low_use_homes"]


def test_vacancy_age_numbers():
    readme = read_text("README.md")
    rates, shares, largest = [], [], []
    for city in ["臺北市", "新北市"]:
        rows = [row for row in read_data("vacancy/age") if row["city"] == city]
        top_rate = max(rows, key=lambda row: row["low_use_rate"])
        top_share = max(rows, key=lambda row: row["estimated_share"])
        assert top_rate["group_name"] == "5年以下"
        assert top_share["group_name"] == "超過40~50年"
        # README 說這個屋齡的住宅本來就最多
        assert top_share == max(rows, key=lambda row: row["stock_share"])
        rates.append(f"{city} {top_rate['low_use_rate']:.2f}%")
        shares.append(f"{top_rate['estimated_share']:.1f}%")
        largest.append(f"{top_share['estimated_share']:.1f}%")
    assert "、".join(rates) in readme
    assert f"低度使用住宅的 {' 與 '.join(shares)}" in readme
    assert f"分別約 {' 與 '.join(largest)}" in readme


def test_house_price_numbers():
    readme = read_text("README.md")
    steps = read_data("lvr/cleaning_steps")
    seasons = len(config.LVR_SEASONS)
    assert f"{seasons} 份實價登錄季檔共 {steps[0]['after']:,} 筆" in readme
    assert f"經過 {len(steps) - 1} 道篩選剩下 {steps[-1]['after']:,} 筆" in readme
    levels = {row["level"]: row["share"] for row in read_data("lvr/geocode_levels")}
    assert f"{levels['exact']:.2%} 可以比對到號" in readme

    names = {"rule": "同區同型態中位數", "hedonic": "特徵價格迴歸", "tree": "LightGBM"}
    for row in read_data("model/metrics"):
        if row["period"] == "test":
            cells = [names[row["model"]], f"{row['median_ape']:.2%}"]
            cells.append(f"{row['within_10_percent']:.2%}")
            assert f"| {' | '.join(cells)} |" in readme
            assert f"{row['sales']:,} 筆交易測試" in readme
    opponent = next(row for row in read_data("model/opponent") if row["period"] == "test")
    assert f"中位數誤差是 {opponent['median_ape']:.2%}" in readme

    guess = read_data("guess/meta")
    assert f"題庫有 {guess['question_count']} 題" in readme
    assert f"各 {guess['per_district']} 題" in readme


def test_local_links_and_files_exist():
    for name in ["README.md", "docs/update_guide.md", "docs/tableau_guide.md"]:
        folder = (config.PROJECT_ROOT / name).parent
        for link in re.findall(r"\]\((?!https?:)([^)#]+)", read_text(name)):
            assert (folder / link).exists(), f"{name} 的連結 {link} 不存在"
    for path in re.findall(
        r"`((?:vacancy|lvr|model)/\w+\.\w+)`", read_text("docs/tableau_guide.md")
    ):
        assert (config.PROCESSED_DIR / path).exists(), path


def test_tableau_files_are_flat():
    """Tableau 說明寫這些檔案只有一層，不能有巢狀的欄位。"""
    paths = set(
        re.findall(r"`((?:vacancy|lvr|model)/\w+)\.json`", read_text("docs/tableau_guide.md"))
    )
    assert paths
    for path in paths:
        for row in read_data(path):
            assert not any(isinstance(value, list | dict) for value in row.values()), path
