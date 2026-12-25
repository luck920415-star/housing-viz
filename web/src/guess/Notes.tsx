import { Sources } from '../Sources'
import type { Meta } from './data'
import { formatError, formatQuarters } from './format'

const DOCS_URL = 'https://github.com/luck920415-star/housing-viz/blob/main/docs'

export function Notes({ meta }: { meta: Meta }) {
  return (
    <section className="notes">
      <h2>資料與模型說明</h2>
      <dl>
        <dt>題目怎麼來</dt>
        <dd>
          {`從 ${formatQuarters(meta.periods.test)}的成交抽 ${meta.question_count} 題，每區 ${meta.per_district} 題，區內依型態的成交比例分配。模型只用 ${formatQuarters(meta.periods.train)}的成交訓練，沒有看過這些題目。`}
        </dd>
        <dt>哪些成交不在裡面</dt>
        <dd>
          題庫只有住宅大樓、華廈與公寓，不含透天厝、預售屋、親友間交易，也不含一次買賣多棟的交易。車位價格沒有分開寫的交易也排除了，所以有車位的住宅比實際少。
        </dd>
        <dt>單價怎麼算</dt>
        <dd>總價扣掉車位價格，再除以扣掉車位面積後的坪數。單位是每坪萬元。</dd>
        <dt>為什麼只有大約位置</dt>
        <dd>
          {`黃色方格每邊 ${meta.cell_meters} 公尺，成交的房子在方格裡面，但不一定在正中間。網站不提供門牌，避免直接對到某一戶。`}
        </dd>
        <dt>模型知道什麼</dt>
        <dd>
          {`和你看到的線索幾乎一樣，位置也只有方格與取整到 ${meta.distance_step} 公尺的捷運距離。不同的地方是模型不看路段名稱，坪數與屋齡則用沒有取整的數字。屋況、裝潢與景觀，你和模型都不知道。`}
        </dd>
        <dt>模型有多準</dt>
        <dd>
          {`在 ${formatQuarters(meta.periods.test)}全部 ${meta.opponent_test.sales.toLocaleString()} 筆成交裡，一半的預測誤差在 ${formatError(meta.opponent_test.median_ape)} 以內。`}
        </dd>
        <dt>模型的拆解怎麼看</dt>
        <dd>
          用 SHAP 把一筆預測拆成各項的倍數，全部乘起來就是模型的預測。互相關聯的項目會分攤影響，所以單獨一項的大小不能當成它對房價的效果。
        </dd>
        <dt>成績存在哪裡</dt>
        <dd>最佳紀錄與玩過的題目只存在你的瀏覽器，不會傳到其他地方。</dd>
      </dl>
      <p>
        完整說明見 <a href={`${DOCS_URL}/model_card.md`}>模型說明</a>與
        <a href={`${DOCS_URL}/cleaning_log.md`}>清理紀錄</a>。底圖由{' '}
        <a href="https://openfreemap.org">OpenFreeMap</a> 提供，圖資來自{' '}
        <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>。
      </p>
      <Sources sources={meta.sources} />
    </section>
  )
}
