# 雙北房市互動網站

以臺北市與新北市為範圍的互動式房市資料網站。資料處理、模型與前端都放在這個 repo，網站本身是靜態網站，沒有後端。

網站：https://luck920415-star.github.io/housing-viz/

目前完成專案骨架與自動部署，兩個模組都還在製作中。

## 模組

| 模組 | 內容 | 範圍 | 狀態 |
|---|---|---|---|
| 空屋之城 | 用夜晚城市的窗戶呈現低度使用（用電）住宅，比較行政區與住宅類型 | 臺北市、新北市 | 製作中 |
| 房價猜猜看 | 猜真實成交的每坪單價，和機器學習模型比較 | 臺北市 | 製作中 |

低度使用住宅是用電量偏低的住宅，不等於空屋。

## 技術

- 資料處理使用 Python、pandas、GeoPandas、DuckDB
- 網站使用 Vite、React、TypeScript
- 測試與部署使用 GitHub Actions、GitHub Pages

## 在本機執行

需要先安裝 [uv](https://docs.astral.sh/uv/) 與 [Node.js](https://nodejs.org/) 22.12 以上版本。以下指令在 macOS 與 Windows 都一樣。

資料端：

```
uv sync
uv run pytest
uv run ruff check .
```

網站：

```
cd web
npm install
npm run dev
```

## 資料夾

| 路徑 | 內容 |
|---|---|
| `pipeline/` | 資料清理、地理編碼、模型與 SQL |
| `data/processed/` | 網站使用的資料，網站上的數字都來自這裡 |
| `data/raw/`、`data/interim/` | 原始檔與中間產物，不進 git |
| `docs/` | 資料字典、清理紀錄、模型說明 |
| `web/` | 網站前端 |

## 文件

- [資料字典](docs/data_dictionary.md)
- [清理紀錄](docs/cleaning_log.md)
- [模型說明](docs/model_card.md)
