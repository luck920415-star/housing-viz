# 資料更新指南

房價猜猜看可以自動更新，空屋之城要手動下載資料。更新不會直接上線，都要先看過數字、改好文件再合併。

## 房價猜猜看，自動更新

流程寫在 `.github/workflows/update.yml`，每月 5 日上午檢查一次。

1. 讀實價登錄網站的季別清單，和 `pipeline/config.py` 的 `LVR_LATEST_SEASON` 比較。沒有新季檔就結束。
2. 有新季檔時，下載全部季檔、最新的門牌位置資料與捷運出入口資料。
3. 依序執行清理、彙整、門牌比對、模型訓練與出題，再執行測試。
4. 把 `config.py` 與 `data/processed/` 的變動放到新分支，名稱是 `data/<季別>`，例如 `data/115S4`。
5. 開一個 issue，列出更新前後的數字、沒通過的測試與要重看的文字。

原始檔與逐筆資料只留在執行當下的主機，不會存進 repo，也不會附在執行紀錄裡。

### 收到 issue 之後

1. 在自己的電腦切到新分支。

   ```
   git fetch
   git switch data/115S4
   ```

2. 看 issue 的表格，數字的變化是否合理。
3. 執行 `uv run pytest`，依沒通過的測試修改文件的表格。不要重新訓練模型，原因見下面的演練結果。段落裡的數字與說法測試不會檢查，要自己看過。
4. 執行前端測試，短分析的說法不再成立時測試會失敗。

   ```
   cd web
   npm test
   ```

5. 提交並推上去，從 issue 裡的連結開 pull request。測試通過後合併，網站會自動部署。

### 期間

- 分析的交易日期取到最新季檔的前一季，跟著 `LVR_LATEST_SEASON` 自動往後移。短分析使用最近四個申報較完整的季別，也會往後移。
- 模型的訓練、驗證與測試期不會自動移動，寫在 `config.py` 的 `MODEL_PERIODS`。移動之後模型的表現與題庫都會大幅改變，模型說明要重寫，所以由人決定。
- 期間沒有移動時，模型的數字仍然會有小變動，因為新季檔裡有較晚申報的舊交易。

### 會停下來的情況

| 訊息 | 原因 | 處理 |
|---|---|---|
| 下載頁找不到季別選單 | 網站改版 | 看下載頁的新格式，修改 `pipeline/update/sources.py` |
| 檔名和預期不同 | 來源換了檔案或格式 | 先確認內容相同，再改檔名的格式 |
| 有幾個車站，設定是幾個 | 捷運資料有新車站 | 查通車日。分析期間結束後才通車的加進 `MRT_EXCLUDED_STATIONS`，已經通車的改 `MRT_STATION_COUNT` |
| 查詢檢查沒有通過 | SQL 和 pandas 重算的結果不同 | 看是哪一支查詢，先找出原因 |

自動更新失敗時會另外開 issue，裡面有執行紀錄的連結。

### 手動試跑

在 GitHub 的 Actions 頁面選「檢查新季檔」，按 Run workflow。試跑會用網站目前最新的季檔重建一次，結果只寫在執行摘要，不會推分支，也不會開 issue。

公開的 repo 連續 60 天沒有活動時，GitHub 會停用排程。到同一個頁面按 Enable workflow 就會恢復。

### 演練結果

2026 年 12 月 25 日在本機把設定退回 115S2，再用同一支程式更新到 115S3。自動下載的季檔、門牌與捷運資料和先前用瀏覽器下載的相同，產生的 `data/processed/` 也和網站上的檔案完全相同。一次重建約 3 分鐘，不含第一次下載全部季檔的時間。

同一天在 GitHub 上試跑 115S3，包含下載共 7 分 41 秒。清理、門牌比對、迴歸的結果與抽到的題目都和本機相同，只有 LightGBM 的數字不同。

| 測試期中位數誤差 | Mac | GitHub 的主機 |
|---|---|---|
| LightGBM | 6.95% | 6.96% |
| 猜題對手 | 7.01% | 7.10% |

亂數種子、執行緒數與套件版本都已經固定，差異來自不同電腦的運算。所以文件的數字要以分支裡的檔案為準，合併之前不要在自己的電腦重新訓練，否則兩邊的數字又會不一致。

## 房價猜猜看，在自己的電腦更新

檢查有沒有新季檔：

```
uv run python -m pipeline.update.check
```

更新到指定的季檔。會自動下載缺少的檔案，最後把報告寫在 `data/interim/update_report.md`：

```
uv run python -m pipeline.update.rebuild --season 115S4
```

只改了程式、不需要新資料時，可以單獨執行需要的步驟，順序如下：

```
uv run python -m pipeline.lvr.build
uv run python -m pipeline.lvr.export
uv run python -m pipeline.lvr.geocode
uv run python -m pipeline.model.train
uv run python -m pipeline.guess.export
```

## 空屋之城，手動更新

內政部不動產資訊平台的 robots.txt 不允許程式抓取匯出網址，所以用瀏覽器下載。低度使用住宅半年發布一次。

1. 到 [低度使用(用電)住宅、待售新成屋](https://pip.moi.gov.tw/Publicize/Info/Z2130)，頁面下方選年度，分別下載全國、臺北市與新北市的 CSV，放進 `data/raw/vacancy/`。檔名結尾要是期別與地區，例如 `_115H1_臺北市.csv`。
2. 在同一頁下載最新的統計資訊簡冊 PDF，放進同一個資料夾。
3. 到「統計資訊主題項目下載區」下載房屋稅籍住宅類數量，依屋齡與依面積各一份，取代舊檔。資料夾裡依屋齡的檔案只能有一份。
4. 修改 `pipeline/config.py` 的 `VACANCY_PERIODS`、`VACANCY_LATEST_BOOKLET`，以及 `VACANCY_SOURCES` 裡的資料期間。
5. 執行下面兩個指令。

   ```
   uv run python -m pipeline.vacancy.build
   uv run python -m pipeline.vacancy.export
   ```

6. 執行 `uv run pytest`，再到 `web/` 執行 `npm test`。沒通過的地方多半是文件的數字，或短分析的說法不再成立。

公布的比率和重算值不符時，`build` 會停下來。要先和簡冊核對，確認是官方檔案的錯誤，才可以放行，並寫進 [清理紀錄](cleaning_log.md)。
