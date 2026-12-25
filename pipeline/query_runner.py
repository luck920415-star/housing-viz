"""執行 pipeline/sql/ 的查詢、檢查結果、輸出成網站用的 JSON。兩個模組共用。"""

from collections.abc import Callable
from pathlib import Path

import duckdb
import pandas as pd

from pipeline import config

# 查詢名稱：（必要欄位，檢查函式）
Queries = dict[str, tuple[list[str], Callable[[pd.DataFrame], None]]]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate(queries: Queries, name: str, table: pd.DataFrame) -> None:
    columns, check_function = queries[name]
    missing = [column for column in columns if column not in table.columns]
    require(not missing, f"缺少欄位：{', '.join(missing)}")
    check_function(table)


def connect(folder: Path, tables: list[str]) -> duckdb.DuckDBPyConnection:
    """把整理好的 Parquet 註冊成表，查詢裡直接用檔名當表名。"""
    connection = duckdb.connect()
    for table in tables:
        path = (folder / f"{table}.parquet").as_posix()
        connection.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{path}')")
    return connection


def write_json(folder: Path, name: str, content: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(content + "\n", encoding="utf-8")


def run_queries(
    prefix: str, queries: Queries, connection: duckdb.DuckDBPyConnection, output_folder: Path
) -> int:
    """逐一執行 <prefix>_<名稱>.sql，通過檢查的才輸出，回傳沒通過的支數。"""
    failed = 0
    for name, (columns, _) in queries.items():
        sql_path = config.SQL_DIR / f"{prefix}_{name}.sql"
        if not sql_path.exists():
            print(f"○ {sql_path.name}：還沒寫")
            continue
        try:
            table = connection.execute(sql_path.read_text(encoding="utf-8")).df()
            validate(queries, name, table)
        except (duckdb.Error, ValueError) as error:
            print(f"✗ {sql_path.name}：{error}")
            failed += 1
            continue
        content = table[columns].to_json(orient="records", force_ascii=False, indent=1)
        write_json(output_folder, name, content)
        print(f"✓ {sql_path.name}：{len(table)} 列，已輸出 {name}.json")
    return failed
