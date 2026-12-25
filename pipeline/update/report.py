"""比較更新前後的數字，寫成給人看的更新報告。"""

import json
import re
from pathlib import Path

from pipeline import config

# 更新後一定要重看的文字。測試只能檢查表格，段落裡的說法要人看
TEXTS = [
    ("docs/cleaning_log.md", "筆數與各段說明"),
    ("docs/model_card.md", "表現、係數與段落裡的數字"),
    ("docs/analysis_age.md", "短分析使用的數字，期間會跟著最新季檔往後移"),
    ("web/src/guess/analysisText.ts", "短分析的說法是否還成立"),
    ("README.md", "「看到什麼」一節的說法，以及截圖是否要重拍"),
]
MODEL_NAMES = {
    "rule": "同區同型態中位數",
    "hedonic": "特徵價格迴歸",
    "tree": "LightGBM",
}


def read(folder: Path, name: str) -> list | dict:
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def snapshot(folder: Path = config.PROCESSED_DIR) -> dict[str, str]:
    """報告要比較的數字，已經轉成文字。"""
    meta = read(folder, "lvr/meta")
    levels = {row["level"]: row for row in read(folder, "lvr/geocode_levels")}
    values = {
        "清理後筆數": f"{meta['sale_count']:,}",
        "交易期間": f"{meta['first_quarter']} 到 {meta['last_quarter']}",
        "短分析的期間": " 到 ".join(meta["complete_quarters"]),
        "門牌比對到號": f"{levels['exact']['share']:.2%}",
        "找不到座標": f"{levels['failed']['sales']:,} 筆",
    }
    for row in read(folder, "model/metrics"):
        if row["period"] == "test":
            values["測試期筆數"] = f"{row['sales']:,}"
            values[f"{MODEL_NAMES[row['model']]}的中位數誤差"] = f"{row['median_ape']:.2%}"
    for row in read(folder, "model/opponent"):
        if row["period"] == "test":
            values["猜題對手的中位數誤差"] = f"{row['median_ape']:.2%}"
    values["可以出題的筆數"] = f"{read(folder, 'guess/meta')['sample_steps'][-1]['after']:,}"
    return values


def failed_tests(output: str) -> list[str]:
    """pytest 輸出裡沒通過的測試，附上訊息的開頭。整份文件的內容會被帶進訊息，所以要截短。"""
    lines = re.findall(r"^FAILED (.+)$", output, flags=re.MULTILINE)
    return [line if len(line) <= 160 else f"{line[:160]}…" for line in lines]


def build(season: str, before: dict[str, str], after: dict[str, str], failed: list[str]) -> str:
    lines = [
        f"# 實價登錄 {season} 的更新結果",
        "",
        "| 項目 | 更新前 | 更新後 |",
        "|---|---|---|",
    ]
    for name, value in after.items():
        old = before.get(name, "－")
        lines.append(f"| {name} | {old} | {value if value != old else '沒有變'} |")
    train, valid, test = (" 到 ".join(config.MODEL_PERIODS[key]) for key in config.MODEL_PERIODS)
    lines += [
        "",
        f"模型的期間沒有變，訓練 {train}、驗證 {valid}、測試 {test}。"
        "測試期的筆數有變時，是因為新季檔裡有較晚申報的交易。題庫已經重新抽過。",
        "",
        "LightGBM 在不同電腦上訓練，結果會有小差異。同一份資料在 Mac 與 GitHub 的主機上，"
        "中位數誤差相差不到 0.1 個百分點，這麼小的變化不要解讀成資料的影響。",
        "",
        "## 合併之前要做的事",
        "",
    ]
    if failed:
        lines.append("下面的測試沒有通過，多半是文件裡的數字還沒更新：")
        lines += [f"- `{test_name}`" for test_name in failed]
    else:
        lines.append("測試全部通過。")
    lines += ["", "請重看這些文字：", ""]
    lines += [f"- [ ] `{path}`：{note}" for path, note in TEXTS]
    return "\n".join(lines) + "\n"
