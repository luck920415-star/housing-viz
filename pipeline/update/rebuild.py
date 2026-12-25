"""下載新季檔並重新產生房價猜猜看的全部資料，最後寫一份更新報告。

執行方式：uv run python -m pipeline.update.rebuild --season 115S4
會改 pipeline/config.py 與 data/processed/，不會提交也不會上傳。
報告在 data/interim/update_report.md。模型的訓練、驗證與測試期不會自動移動。
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from pipeline import config
from pipeline.update import report, sources

CONFIG_PATH = Path(config.__file__)
REPORT_PATH = config.INTERIM_DIR / "update_report.md"
STEPS = [
    "pipeline.lvr.build",
    "pipeline.lvr.export",
    "pipeline.lvr.geocode",
    "pipeline.model.train",
    "pipeline.guess.export",
]


def set_constant(text: str, name: str, value: str) -> str:
    """改掉 config.py 裡的一個文字設定，找不到或不只一個就停下來。"""
    text, count = re.subn(rf'^{name} = ".*"$', f'{name} = "{value}"', text, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"config.py 應該剛好有一行 {name}，實際 {count} 行")
    return text


def download(season: str) -> dict[str, str]:
    """下載缺少的原始檔，回傳要寫進 config.py 的設定。"""
    for key in config.LVR_CITIES:
        for name in config.list_seasons(config.LVR_FIRST_SEASON, season):
            sources.download_season(name, config.CITIES[key].lvr_code)
    return {
        "LVR_LATEST_SEASON": season,
        "ADDRESS_FILE": sources.download_latest(
            sources.ADDRESS_URL, "address", sources.ADDRESS_PATTERN
        ),
        "MRT_FILE": sources.download_latest(sources.MRT_URL, "mrt", sources.MRT_PATTERN),
    }


def run_tests() -> list[str]:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-rf", "--tb=no"],
        cwd=config.PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        # Windows 的子程序預設不是 UTF-8，中文訊息會變成亂碼。COLUMNS 避免訊息被截斷
        env={**os.environ, "PYTHONUTF8": "1", "COLUMNS": "240"},
    )
    print(result.stdout)
    # 0 是全部通過，1 是有測試沒過，其他代表測試本身跑不起來
    if result.returncode > 1:
        raise RuntimeError(f"測試無法執行\n{result.stderr}")
    return report.failed_tests(result.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--season", required=True, help="要更新到哪一份季檔，例如 115S4")
    season = parser.parse_args().season
    if not re.fullmatch(sources.SEASON_PATTERN, season):
        parser.error("季別的格式是 115S4")
    if sources.season_order(season) < sources.season_order(config.LVR_LATEST_SEASON):
        parser.error(f"目前已經使用到 {config.LVR_LATEST_SEASON}，不能往回改")

    before = report.snapshot()
    text = CONFIG_PATH.read_text(encoding="utf-8")
    for name, value in download(season).items():
        text = set_constant(text, name, value)
    CONFIG_PATH.write_text(text, encoding="utf-8")

    # 每一步都是新的程序，才會讀到改過的設定。有一步失敗就停
    for step in STEPS:
        print(f"\n== {step}", flush=True)
        subprocess.run([sys.executable, "-m", step], cwd=config.PROJECT_ROOT, check=True)

    failed = run_tests()
    REPORT_PATH.write_text(
        report.build(season, before, report.snapshot(), failed), encoding="utf-8"
    )
    print(f"更新報告：{REPORT_PATH.relative_to(config.PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
