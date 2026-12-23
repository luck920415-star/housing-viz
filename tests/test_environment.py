"""確認主要套件在這台電腦上能用，換電腦（Mac／Windows）時先跑這裡。"""

import duckdb
import pandas as pd
import pytest
from pyproj import Transformer

from pipeline import config


def test_duckdb_reads_parquet_with_chinese_text(tmp_path):
    parquet_path = tmp_path / "sample.parquet"
    pd.DataFrame({"district": ["測試區", "測試區", "另一區"]}).to_parquet(parquet_path)

    rows = duckdb.execute(
        "SELECT district, count(*) FROM read_parquet(?) GROUP BY district ORDER BY count(*) DESC",
        [str(parquet_path)],
    ).fetchall()

    assert rows == [("測試區", 2), ("另一區", 1)]


def test_twd97_central_meridian_converts_to_121_degrees():
    # TWD97 TM2 臺灣本島的中央經線是東經 121 度，對應的 x 座標是 250,000 公尺
    transformer = Transformer.from_crs(config.SOURCE_CRS, config.WEB_CRS, always_xy=True)
    longitude, latitude = transformer.transform(250_000, 2_770_000)

    assert longitude == pytest.approx(121.0)
    assert 24 < latitude < 26
