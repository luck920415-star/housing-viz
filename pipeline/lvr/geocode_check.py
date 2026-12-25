"""隨機抽 30 筆，把比對到的座標畫在電子地圖上，供人工檢查門牌。

執行方式：uv run python -m pipeline.lvr.geocode_check
輸出 data/interim/lvr/geocode_check.png，圖上有門牌，只留在本機。
"""

import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from pipeline import config
from pipeline.lvr.address import door_key

OUTPUT_DIR = config.INTERIM_DIR / "lvr"
# 國土測繪中心通用版電子地圖，放大後看得到門牌號碼
TILE_URL = "https://wmts.nlsc.gov.tw/wmts/EMAP/default/GoogleMapsCompatible/{z}/{y}/{x}"
ZOOM = 19
TILE_SIZE = 256
VIEW = 300
SAMPLE_SIZE = 30
COLUMNS = 6
LABEL_HEIGHT = 24
FONTS = ["PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc", "msjh.ttc"]


def tile_position(lon: float, lat: float) -> tuple[float, float]:
    """經緯度換算成圖磚座標，小數部分是圖磚裡的位置。"""
    scale = 2**ZOOM
    x = (lon + 180) / 360 * scale
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * scale
    return x, y


def read_tile(x: int, y: int) -> Image.Image:
    request = urllib.request.Request(
        TILE_URL.format(z=ZOOM, x=x, y=y), headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return Image.open(BytesIO(response.read())).convert("RGB")


def draw_view(lon: float, lat: float) -> Image.Image:
    """以座標為中心的一小塊地圖，中心畫紅圈。"""
    x, y = tile_position(lon, lat)
    canvas = Image.new("RGB", (TILE_SIZE * 3, TILE_SIZE * 3), "white")
    offsets = [(column, row) for column in range(3) for row in range(3)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        tiles = pool.map(lambda o: read_tile(int(x) - 1 + o[0], int(y) - 1 + o[1]), offsets)
        for (column, row), tile in zip(offsets, tiles, strict=True):
            canvas.paste(tile, (column * TILE_SIZE, row * TILE_SIZE))
    center_x = (x - int(x) + 1) * TILE_SIZE
    center_y = (y - int(y) + 1) * TILE_SIZE
    draw = ImageDraw.Draw(canvas)
    draw.ellipse([center_x - 7, center_y - 7, center_x + 7, center_y + 7], outline="red", width=3)
    half = VIEW / 2
    left, top = round(center_x - half), round(center_y - half)
    return canvas.crop((left, top, left + VIEW, top + VIEW))


def load_font() -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in FONTS:
        try:
            return ImageFont.truetype(name, 15)
        except OSError:
            continue
    return ImageFont.load_default()


def main() -> None:
    sales = pd.read_parquet(OUTPUT_DIR / "sale.parquet", columns=["sale_id", "district", "address"])
    location = pd.read_parquet(OUTPUT_DIR / "location.parquet")
    exact = sales.merge(location[location["match_level"] == "exact"], on="sale_id")
    sample = exact.sample(SAMPLE_SIZE, random_state=2026).sort_values("district")

    font = load_font()
    rows = math.ceil(SAMPLE_SIZE / COLUMNS)
    cell_height = VIEW + LABEL_HEIGHT
    sheet = Image.new("RGB", (COLUMNS * VIEW, rows * cell_height), "white")
    draw = ImageDraw.Draw(sheet)
    for index, row in enumerate(sample.itertuples()):
        left = index % COLUMNS * VIEW
        top = index // COLUMNS * cell_height
        label = f"{index + 1}. {row.district}{door_key(row.address)}"
        draw.text((left + 4, top + 2), label, fill="black", font=font)
        sheet.paste(draw_view(row.lon, row.lat), (left, top + LABEL_HEIGHT))
        draw.rectangle([left, top, left + VIEW - 1, top + cell_height - 1], outline="black")
    path = OUTPUT_DIR / "geocode_check.png"
    sheet.save(path)
    print(f"已輸出 {path.relative_to(config.PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
