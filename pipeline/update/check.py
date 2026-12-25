"""檢查實價登錄有沒有比目前設定更新的季檔。

執行方式：uv run python -m pipeline.update.check
在 GitHub Actions 執行時，另外把結果寫成後續步驟可以讀的輸出。
"""

import os
from pathlib import Path

from pipeline import config
from pipeline.update.sources import published_seasons, season_order


def newer_season(published: list[str], current: str) -> str | None:
    """已經發布、比目前設定新的最後一季，沒有就是空值。"""
    latest = published[-1]
    return latest if season_order(latest) > season_order(current) else None


def main() -> None:
    published = published_seasons()
    season = newer_season(published, config.LVR_LATEST_SEASON)
    print(f"網站最新的季檔是 {published[-1]}，目前使用到 {config.LVR_LATEST_SEASON}")
    if season:
        print(f"有新季檔。更新指令：uv run python -m pipeline.update.rebuild --season {season}")
    else:
        print("沒有新季檔")
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as file:
            file.write(f"season={season or ''}\nlatest={published[-1]}\n")


if __name__ == "__main__":
    main()
