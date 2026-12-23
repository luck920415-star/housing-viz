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

# 空屋之城的期間。109 年起才是半年一期，折線圖從這裡開始
VACANCY_PERIODS = [f"{year}H{half}" for year in range(109, 115) for half in (1, 2)]
VACANCY_LATEST_PERIOD = VACANCY_PERIODS[-1]
VACANCY_LATEST_BOOKLET = "booklet_115-07_data114H2.pdf"

# 每扇窗代表的宅數
HOMES_PER_WINDOW = 100

# 官方認定低度使用的標準：平均每月用電度數小於等於這個值
LOW_USE_KWH = 60

# 網站頁尾的資料出處
VACANCY_SOURCES = [
    {
        "name": "低度使用(用電)住宅、待售新成屋",
        "agency": "內政部不動產資訊平台",
        "period": "109 年上半年到 114 年下半年",
        "license": "網站標示著作權屬內政部，未標示開放授權條款",
        "url": "https://pip.moi.gov.tw/Publicize/Info/Z2130",
    },
    {
        "name": "房屋稅籍住宅類數量（依屋齡、依面積）",
        "agency": "內政部不動產資訊平台",
        "period": "109 年第 2 季到 114 年第 4 季",
        "license": "網站標示著作權屬內政部，未標示開放授權條款",
        "url": "https://pip.moi.gov.tw/",
    },
    {
        "name": "鄉鎮市區界線(TWD97經緯度)",
        "agency": "內政部國土測繪中心",
        "period": "114 年 3 月 18 日版",
        "license": "政府資料開放授權條款第 1 版",
        "url": "https://data.gov.tw/dataset/7441",
    },
]
LVR_CITIES = ["taipei"]

# 臺北市門牌位置資料用的行政區代碼
TAIPEI_DISTRICT_CODES = {
    "63000010": "松山區",
    "63000020": "信義區",
    "63000030": "大安區",
    "63000040": "中山區",
    "63000050": "中正區",
    "63000060": "大同區",
    "63000070": "萬華區",
    "63000080": "文山區",
    "63000090": "南港區",
    "63000100": "內湖區",
    "63000110": "士林區",
    "63000120": "北投區",
}

# 座標系統：來源資料預期是 TWD97 TM2，網頁統一用 WGS84
SOURCE_CRS = "EPSG:3826"
WEB_CRS = "EPSG:4326"
