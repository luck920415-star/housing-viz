"""專案設定：路徑與縣市。

程式其他地方不要寫死縣市代碼或路徑，一律從這裡讀。
實價登錄的排除條件由 Luke 在 2026-12-25 決定，理由與筆數見 docs/cleaning_log.md。
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta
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
BOUNDARY_SOURCE = {
    "name": "鄉鎮市區界線(TWD97經緯度)",
    "agency": "內政部國土測繪中心",
    "period": "114 年 3 月 18 日版",
    "license": "政府資料開放授權條款第 1 版",
    "url": "https://data.gov.tw/dataset/7441",
}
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
    BOUNDARY_SOURCE,
]

# ---- 實價登錄 ----
LVR_CITIES = ["taipei"]


def list_seasons(first: str, last: str) -> list[str]:
    """兩份季檔之間的所有季別，包含頭尾。109S4 的下一季是 110S1。"""
    (first_year, first_quarter), (last_year, last_quarter) = (
        map(int, season.split("S")) for season in (first, last)
    )
    numbers = range(first_year * 4 + first_quarter - 1, last_year * 4 + last_quarter)
    return [f"{number // 4}S{number % 4 + 1}" for number in numbers]


def quarter_start(season: str) -> date:
    """民國年季的第一天，115S3 是 2026-07-01。"""
    year, quarter = map(int, season.split("S"))
    return date(year + 1911, quarter * 3 - 2, 1)


def season_name(season: str) -> str:
    year, quarter = season.split("S")
    return f"{year} 年第 {quarter} 季"


def file_version(name: str) -> str:
    """檔名結尾的日期寫成「115 年 12 月 2 日版」，西元與民國年都可以。"""
    year, month, day = map(int, re.search(r"_(\d{3,4})(\d{2})(\d{2})\.", name).groups())
    return f"{year - 1911 if year > 1911 else year} 年 {month} 月 {day} 日版"


# 要讀的季檔。季檔依登記時間分，不等於交易時間，所以另外用交易日期限定期間。
# 有新季檔時只改最後一季，pipeline.update.rebuild 會自動改這一行
LVR_FIRST_SEASON = "109S1"
LVR_LATEST_SEASON = "115S3"
LVR_SEASONS = list_seasons(LVR_FIRST_SEASON, LVR_LATEST_SEASON)
# 最後一季的交易還沒申報齊，所以交易日期只取到季檔的前一季
LVR_FIRST_DATE = quarter_start(LVR_FIRST_SEASON).isoformat()
LVR_LAST_DATE = (quarter_start(LVR_LATEST_SEASON) - timedelta(days=1)).isoformat()

SQM_TO_PING = 0.3025

LVR_SUBJECTS = ["房地(土地+建物)", "房地(土地+建物)+車位"]
LVR_HOME_TYPES = ["住宅大樓", "華廈", "公寓"]
# 109 年第 3 季以前的型態多一類「套房」，依總樓層歸到上面的型態，好和之後的分類一致。
# 5 層以下分不出是公寓還是華廈，不歸類
LVR_STUDIO_TYPE = "套房"
LVR_STUDIO_FLOOR_RULES = {"住宅大樓": (11, 99), "華廈": (6, 10)}
LVR_HOME_USES = ["住家用", "住商用"]

# 預售屋在交屋登記時會進到買賣檔，成交日是當年簽約的日期。
# 109 年第 3 季以前的備註寫「土地及建物分次登記案件」，之後寫「預售屋、或土地及建物分件登記案件」
LVR_PRESALE_PATTERN = r"預售|分件登記|分次登記"

# 不是一般買賣價格的交易。值是正規表示式，比對備註欄；一筆可能同時符合好幾類
LVR_SPECIAL_PATTERNS = {
    "親友或特殊關係": (
        r"親友|員工|特殊關係|親等|等親|親屬|配偶|夫妻|父子|父女|母子|母女|兄弟|姊妹|姐妹"
    ),
    "債權債務": r"債權債務|債務抵償|抵債務",
    "急買急賣": r"急買急賣",
    "政府標讓售": r"標讓售|標售|政府機關承購",
    "瑕疵或民俗因素": r"瑕疵物件|民情風俗|海砂屋|輻射屋|凶宅|非自然死亡",
    "重建或都更": r"重建或重劃|都更等效益|權利變換|合建",
    "持分交易": r"持分(?:之|房地)?(?:買賣|交易|移轉)|部分持分",
    "攤位": r"攤位",
    "抵繳股款": r"抵繳",
}

# 增建只加旗標，不排除。109 年第 3 季以前只寫「含增建或未登記建物」，沒有分類
LVR_ADDITION_PATTERNS = {
    "has_balcony_addition": r"(?:陽台|陽臺|平台)外[推移]|陽台加窗",
    "has_mezzanine": r"夾層",
    "has_rooftop_addition": r"頂樓加蓋|頂樓增建|頂加",
    "has_other_addition": r"其他增建|(?<!增建或)未登記建物",
    "has_unspecified_addition": r"含增建或未登記建物",
}

# 其他會影響價格或需要說明的備註，只加旗標
LVR_NOTE_FLAGS = {
    "has_lease": r"含租約",
    "is_bare_shell": r"毛胚",
    "price_includes_extras": r"含裝潢|含傢俱|含家電|含仲介費|含土地增值稅|含地政士",
}

# 單價離群值旗標：同區、同型態、同年的 log(單價) 超出四分位距的幾倍。
# 只供檢視，不排除。建模用的門檻在第四階段只用訓練期計算
LVR_OUTLIER_IQR = 3

# 小於這個坪數的多半不像完整的一戶，只加旗標，第四階段再決定
LVR_TINY_PING = 5

# 一組少於這個筆數就不公布中位數，避免少數幾筆決定結果
LVR_MIN_GROUP_SIZE = 10

LVR_SOURCE = {
    "name": "不動產買賣實價登錄批次資料",
    "agency": "內政部地政司",
    "period": (
        f"季檔 {season_name(LVR_FIRST_SEASON)}到 {season_name(LVR_LATEST_SEASON)}，"
        f"交易日期 {season_name(LVR_FIRST_SEASON)}到 {season_name(LVR_SEASONS[-2])}"
    ),
    "license": "政府資料開放授權條款第 1 版",
    "url": "https://data.gov.tw/dataset/77051",
}

# ---- 捷運 ----
MRT_FILE = "臺北捷運車站出入口座標_1150804.csv"
# 檔案裡有、但最後一筆交易之後才通車的車站，算距離時排除。
# 廣慈/奉天宮站在 2026-08-30 通車（中央社 https://cna.com.tw/news/aloc/202608300078.aspx）
MRT_EXCLUDED_STATIONS = ["廣慈/奉天宮"]
# 排除之後的車站數。換新版檔案時數目不同，代表有新車站，要先查通車日再決定排不排除
MRT_STATION_COUNT = 118
MRT_SOURCE = {
    "name": "臺北捷運車站出入口座標",
    "agency": "臺北大眾捷運股份有限公司",
    "period": file_version(MRT_FILE),
    "license": "政府資料開放授權條款第 1 版",
    "url": "https://data.gov.tw/dataset/128428",
}

# ---- 門牌位置 ----
# 每月更新，pipeline.update.rebuild 會自動改成下載到的版本
ADDRESS_FILE = "臺北市門牌位置數值資料_20261202.CSV"
ADDRESS_SOURCE = {
    "name": "臺北市門牌位置數值資料",
    "agency": "臺北市政府民政局",
    "period": file_version(ADDRESS_FILE),
    "license": "政府資料開放授權條款第 1 版",
    "url": "https://data.gov.tw/dataset/155472",
}

# ---- 房價模型 ----
# 依交易季別切分（Luke 於 2026-12-25 決定）。115Q2 還沒申報齊，不使用
MODEL_PERIODS = {
    "train": ("109Q1", "113Q4"),
    "valid": ("114Q1", "114Q2"),
    "test": ("114Q3", "115Q1"),
}
# 離群值門檻只用訓練期計算，而且只從訓練資料排除
MODEL_OUTLIER_IQR = 3
# 簡單規則用訓練期最後幾季的中位數，少於這個筆數就改用全市同型態的中位數
RULE_QUARTERS = 4
RULE_MIN_SALES = 10
# 房價指數以訓練期最後幾季的平均當作預測時的價格水準
INDEX_BASE_QUARTERS = 2
INDEX_BASE_CANDIDATES = [1, 2, 4]
MODEL_SEED = 2026
# LightGBM 的設定在驗證期挑，取中位數絕對百分比誤差最小的一組
TREE_PARAMS = {
    "learning_rate": 0.05,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
}
TREE_CANDIDATES = [
    {"num_leaves": leaves, "min_data_in_leaf": size}
    for leaves in (31, 63, 127)
    for size in (20, 50)
]
TREE_MAX_ROUNDS = 3000

# ---- 房價猜猜看（Luke 於 2026-12-25 決定）----
# 玩家只看得到方格中心與取整的捷運距離，猜題的對手也用同樣的位置訓練
GUESS_CELL_METERS = 200
GUESS_DISTANCE_STEP = 50
GUESS_PER_DISTRICT = 25
GUESS_MIN_PER_TYPE = 3
# 方格內門牌太少，或同一方格內同一路段的門牌太少的不出題，避免容易對到某一戶
GUESS_MIN_DOORS_IN_CELL = 20
GUESS_MIN_DOORS_ON_ROAD = 5
GUESS_ROUND_SIZE = 5
GUESS_SEED = 2026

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
