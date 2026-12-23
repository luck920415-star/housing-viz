"""雙北行政區界線：檢查接縫、簡化、輸出 GeoJSON。

執行方式：uv run python -m pipeline.vacancy.boundary
"""

import geopandas as gpd
import shapely

from pipeline import config

OUTPUT_PATH = config.PROCESSED_DIR / "vacancy" / "districts.geojson"
SHAPEFILE = "TOWN_MOI_1140318.shp"

# 簡化程度（公尺）與經緯度小數位數，約 1 公尺
SIMPLIFY_METERS = 40
COORDINATE_DIGITS = 0.00001


def read_districts() -> gpd.GeoDataFrame:
    path = next((config.RAW_DIR / "boundary").glob("*.zip"))
    towns = gpd.read_file(f"zip://{path}!{SHAPEFILE}")
    names = [config.CITIES[key].name for key in config.VACANCY_CITIES]
    districts = towns.loc[towns["COUNTYNAME"].isin(names), ["COUNTYNAME", "TOWNNAME", "geometry"]]
    return districts.rename(columns={"COUNTYNAME": "city", "TOWNNAME": "district"})


def check_districts(districts: gpd.GeoDataFrame) -> None:
    """行政區數要對，而且相鄰的區共用同一條邊，沒有重疊或縫隙。"""
    for key in config.VACANCY_CITIES:
        city = config.CITIES[key]
        count = (districts["city"] == city.name).sum()
        if count != city.district_count:
            raise ValueError(f"{city.name}有 {count} 區，應為 {city.district_count} 區")
    if not shapely.coverage_is_valid(districts.geometry.values):
        raise ValueError("行政區界線有重疊或縫隙")


def main() -> None:
    # 換成公尺才能用公尺設定簡化程度
    districts = read_districts().to_crs(config.SOURCE_CRS)
    check_districts(districts)
    original_area = districts.area

    # 一起簡化，相鄰的區會維持共用同一條邊
    simplified = districts.set_geometry(
        shapely.coverage_simplify(districts.geometry.values, SIMPLIFY_METERS),
        crs=districts.crs,
    )
    check_districts(simplified)
    area_change = (simplified.area / original_area - 1).abs().max()

    # 每區內部的代表點，用來排列街區與放宅數圓圈
    points = simplified.representative_point().to_crs(config.WEB_CRS)

    result = simplified.to_crs(config.WEB_CRS)
    result["lon"] = points.x.round(5)
    result["lat"] = points.y.round(5)
    result["geometry"] = shapely.set_precision(result.geometry.values, COORDINATE_DIGITS)
    result = result.sort_values(["city", "district"])

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(result.to_json(drop_id=True, ensure_ascii=False), encoding="utf-8")
    size_kb = OUTPUT_PATH.stat().st_size / 1024
    print(f"接縫檢查通過，{len(result)} 區，單區面積變化最多 {area_change:.2%}")
    print(f"已輸出 {OUTPUT_PATH.relative_to(config.PROJECT_ROOT)}（{size_kb:.0f} KB）")


if __name__ == "__main__":
    main()
