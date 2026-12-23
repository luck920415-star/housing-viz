import type { VacancyData } from './data'
import { formatPeriod } from './format'

const DOCS_URL = 'https://github.com/luck920415-star/housing-viz/blob/main'

export function Notes({ data }: { data: VacancyData }) {
  const { meta } = data
  return (
    <section className="notes">
      <h2>資料說明</h2>
      <dl>
        <dt>低度使用住宅是什麼</dt>
        <dd>
          {`內政部把房屋稅籍的住宅和台電的用電資料比對，平均每月用電在 ${meta.low_use_kwh} 度以下的，稱為低度使用（用電）住宅。只計算自然人與私法人持有的住宅，不含政府持有的社會住宅。`}
        </dd>
        <dt>不等於空屋</dt>
        <dd>資料只有用電量，看不出屋內有沒有人住，也看不出用電少的原因。</dd>
        <dt>宅數是推估值</dt>
        <dd>
          {`不是每一宅都比對得到用電資料。官方先算出比對成功的住宅裡有多少比率是低度使用，再乘上房屋稅籍的住宅數，得到宅數。`}
        </dd>
        <dt>為什麼只比同一個半年</dt>
        <dd>
          {`上半年用 5、6 月的平均用電，下半年用 11、12 月的平均用電。這是抄表月份，實際用電期間是 3、4 月與 9、10 月。兩個半年的用電季節不同，所以歷年比較分開看。`}
        </dd>
        <dt>窗戶怎麼畫</dt>
        <dd>
          {`一扇窗代表 ${meta.homes_per_window} 宅，總窗數與暗窗數各自四捨五入。窗戶的位置、大樓的高低與排列都是示意，不代表哪一棟真的低度使用。住宅很少的區，窗戶的比例會和實際比率有落差，請以標示的數字為準。`}
        </dd>
        <dt>屋齡別的宅數是估算</dt>
        <dd>官方只公布屋齡別的比率。網站用比率乘上同期、同屋齡的住宅數估算宅數。面積別的分組和住宅數資料對不起來，所以只列比率。</dd>
        <dt>重新計算的比率</dt>
        <dd>
          {`官網下載檔裡，${meta.recomputed_periods.map(formatPeriod).join('、')}的比率小數被截掉。網站改用宅數除以住宅數重算，結果和官方簡冊相符。`}
        </dd>
      </dl>
      <p>
        完整的處理紀錄見 <a href={`${DOCS_URL}/docs/cleaning_log.md`}>清理紀錄</a>與
        <a href={`${DOCS_URL}/docs/data_dictionary.md`}>資料字典</a>。
      </p>

      <h2>資料來源</h2>
      <div className="table-scroll">
        <table className="sources">
          <thead>
            <tr>
              <th scope="col">資料</th>
              <th scope="col">提供機關</th>
              <th scope="col">資料期間</th>
              <th scope="col">授權</th>
            </tr>
          </thead>
          <tbody>
            {meta.sources.map((source) => (
              <tr key={source.name}>
                <th scope="row">
                  <a href={source.url}>{source.name}</a>
                </th>
                <td data-label="提供機關">{source.agency}</td>
                <td data-label="資料期間">{source.period}</td>
                <td data-label="授權">{source.license}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
