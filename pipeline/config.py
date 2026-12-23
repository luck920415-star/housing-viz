"""專案設定：路徑與縣市。

程式其他地方不要寫死縣市代碼或路徑，一律從這裡讀。
排除條件與異常值門檻要先和 Luke 確認，第三階段再加進來。
"""

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
SAMPLE_DIR = DATA_DIR / "sample"
PROCESSED_DIR = DATA_DIR / "processed"
SQL_DIR = PROJECT_ROOT / "pipeline" / "sql"


@dataclass(frozen=True)
class City:
    """一個縣市的設定。"""

    name: str
    lvr_code: str  # 實價登錄檔名開頭的縣市代碼，例如 a_lvr_land_a.csv 的 a
    district_count: int  # 行政區數，用來檢查資料有沒有缺區


CITIES = {
    "taipei": City(name="臺北市", lvr_code="a", district_count=12),
    "new_taipei": City(name="新北市", lvr_code="f", district_count=29),
}

# 各模組涵蓋的縣市
VACANCY_CITIES = ["taipei", "new_taipei"]
LVR_CITIES = ["taipei"]

# 座標系統：來源資料預期是 TWD97 TM2，網頁統一用 WGS84
SOURCE_CRS = "EPSG:3826"
WEB_CRS = "EPSG:4326"
