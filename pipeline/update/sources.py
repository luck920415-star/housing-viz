"""從資料來源的網站下載房價猜猜看需要的原始檔，放進 data/raw/。

只用網站公開的下載網址，一次一個檔案，已經有的不重抓。
空屋之城的資料不在這裡。內政部不動產資訊平台的 robots.txt 不允許程式抓取匯出網址，要用瀏覽器下載。
"""

import re
import shutil
import time
import urllib.parse
import urllib.request
from email.message import Message
from pathlib import Path

from pipeline import config

LVR_SITE = "https://plvr.land.moi.gov.tw"
DATA_TAIPEI = "https://data.taipei/api/dataset"
ADDRESS_URL = (
    f"{DATA_TAIPEI}/b7c8e724-1e98-45ee-a0bd-f3840623ed97"
    "/resource/ce76ca0c-7f94-4935-ab47-1d2a41ca2abb/download"
)
MRT_URL = (
    f"{DATA_TAIPEI}/cfa4778c-62c1-497b-b704-756231de348b"
    "/resource/307a7f61-e302-4108-a817-877ccbfca7c1/download"
)
ADDRESS_PATTERN = r"臺北市門牌位置數值資料_\d{8}\.(?:CSV|csv)"
MRT_PATTERN = r"臺北捷運車站出入口座標_\d{7}\.csv"
SEASON_PATTERN = r"\d{3}S[1-4]"
TIMEOUT = 60
# 連續下載之間停一下，不要給來源網站太大的負擔
PAUSE = 1.0


def season_order(season: str) -> tuple[int, int]:
    year, quarter = season.split("S")
    return int(year), int(quarter)


def parse_seasons(page: str) -> list[str]:
    """從下載頁的選單取出已經發布的季別，由舊到新。"""
    seasons = re.findall(rf'<option value="({SEASON_PATTERN})"', page)
    if not seasons:
        raise ValueError("下載頁找不到季別選單，網站可能改版了")
    return sorted(set(seasons), key=season_order)


def published_seasons() -> list[str]:
    with urllib.request.urlopen(f"{LVR_SITE}/DownloadSeason_ajax_list", timeout=TIMEOUT) as page:
        return parse_seasons(page.read().decode("utf-8"))


def file_name(headers: Message, pattern: str) -> str:
    """伺服器回傳的檔名。檔名會寫進 config.py，所以格式一定要符合預期。"""
    match = re.search(r"filename\*=UTF-8''([^;]+)", headers.get("Content-Disposition", ""))
    if not match:
        raise ValueError("伺服器沒有提供檔名")
    name = urllib.parse.unquote(match.group(1))
    if not re.fullmatch(pattern, name):
        raise ValueError(f"檔名和預期不同：{name!r}")
    return name


def save(response, path: Path) -> None:
    """先寫到暫存檔，大小正確才改成正式檔名，下載中斷時不會留下壞掉的檔案。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    with partial.open("wb") as file:
        shutil.copyfileobj(response, file)
    expected = response.headers.get("Content-Length")
    if expected and partial.stat().st_size != int(expected):
        raise ValueError(f"{path.name} 下載不完整")
    partial.replace(path)


def download_season(season: str, lvr_code: str) -> Path:
    """下載一個縣市一季的買賣主檔。"""
    name = f"{lvr_code.upper()}_lvr_land_A.csv"
    path = config.RAW_DIR / "lvr" / season / name
    if path.exists():
        return path
    query = urllib.parse.urlencode({"season": season, "fileName": name})
    with urllib.request.urlopen(f"{LVR_SITE}/DownloadSeason?{query}", timeout=TIMEOUT) as response:
        save(response, path)
    # 季別不存在時，網站可能回傳錯誤頁而不是 CSV
    if not path.read_bytes()[:200].decode("utf-8-sig", errors="ignore").startswith("鄉鎮市區"):
        path.unlink()
        raise ValueError(f"{season} 下載到的不是季檔")
    print(f"已下載 {season}（{path.stat().st_size / 1e6:.1f} MB）")
    time.sleep(PAUSE)
    return path


def download_latest(url: str, folder: str, pattern: str) -> str:
    """下載臺北市資料大平臺目前的版本，回傳檔名。"""
    with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
        name = file_name(response.headers, pattern)
        path = config.RAW_DIR / folder / name
        if not path.exists():
            save(response, path)
            print(f"已下載 {name}（{path.stat().st_size / 1e6:.1f} MB）")
    return name
