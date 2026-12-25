# 雙北房市互動網站

以臺北市與新北市為範圍的互動式房市資料網站。資料處理、模型與前端都放在這個 repo，網站本身是靜態網站，沒有後端。

網站：https://luck920415-star.github.io/housing-viz/

兩個模組都可以使用，房價猜猜看的短分析還在寫。

## 模組

| 模組 | 內容 | 範圍 | 狀態 |
|---|---|---|---|
| 空屋之城 | 用夜晚城市的窗戶呈現低度使用（用電）住宅，比較行政區、屋齡與面積，附一篇短分析 | 臺北市、新北市 | 完成 |
| 房價猜猜看 | 從方格位置與房屋條件猜真實成交的每坪單價，和機器學習模型比誰接近，揭曉後可以看模型怎麼猜 | 臺北市 | 遊戲完成，短分析撰寫中 |

低度使用住宅是用電量偏低的住宅，不等於空屋。

## 技術

- 資料處理使用 Python、pandas、GeoPandas、DuckDB
- 網站使用 Vite、React、TypeScript、Canvas、MapLibre GL JS、D3
- 測試與部署使用 GitHub Actions、GitHub Pages

## 在本機執行

需要先安裝 [uv](https://docs.astral.sh/uv/) 與 [Node.js](https://nodejs.org/) 22.12 以上版本。以下指令在 macOS 與 Windows 都一樣。

資料端：

```
uv sync
uv run pytest
uv run ruff check .
```

重新產生空屋之城的資料，要先把原始檔放進 `data/raw/`：

```
uv run python -m pipeline.vacancy.build
uv run python -m pipeline.vacancy.boundary
uv run python -m pipeline.vacancy.export
```

重新清理實價登錄，季檔放在 `data/raw/lvr/<年季>/`：

```
uv run python -m pipeline.lvr.build
uv run python -m pipeline.lvr.export
```

比對門牌座標、訓練房價模型並產生題庫，門牌位置資料放在 `data/raw/address/`，捷運出入口放在 `data/raw/mrt/`：

```
uv run python -m pipeline.lvr.geocode
uv run python -m pipeline.model.train
uv run python -m pipeline.guess.export
```

網站：

```
cd web
npm install
npm test
npm run dev
```

## 資料夾

| 路徑 | 內容 |
|---|---|
| `pipeline/` | 資料清理、地理編碼、模型、出題與 SQL |
| `data/processed/` | 網站使用的資料，網站上的數字都來自這裡 |
| `data/raw/`、`data/interim/` | 原始檔與中間產物，不進 git |
| `docs/` | 資料字典、清理紀錄、模型說明 |
| `web/` | 網站前端 |

## 文件

- [資料字典](docs/data_dictionary.md)
- [清理紀錄](docs/cleaning_log.md)
- [資料可行性檢查](docs/data_check.md)
- [SQL 查詢](pipeline/sql/README.md)
- [模型說明](docs/model_card.md)
