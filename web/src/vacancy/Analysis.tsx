import { analyzeAge, type CityFinding } from './ageFindings'
import { MARK } from './colors'
import type { VacancyData } from './data'
import { formatGroup, formatPeriod, formatRate, formatShare } from './format'

const STOCK_COLOR = '#6b78ab'

function ShareChart({ finding, max }: { finding: CityFinding; max: number }) {
  return (
    <table className="group-bars share-bars">
      <caption>{finding.city}</caption>
      <thead>
        <tr>
          <th scope="col">屋齡</th>
          <th scope="col" className="bar-cell">
            <span className="visually-hidden">長條圖</span>
          </th>
          <th scope="col" className="number">
            占低度使用
          </th>
          <th scope="col" className="number">
            占全部住宅
          </th>
        </tr>
      </thead>
      <tbody>
        {finding.rows.map((row) => (
          <tr key={row.group_order}>
            <th scope="row">{formatGroup(row.group_name)}</th>
            <td className="bar-cell">
              <span className="pair">
                <span className="bar" style={{ width: `${(row.estimated_share / max) * 100}%`, background: MARK }} />
                <span className="bar" style={{ width: `${(row.stock_share / max) * 100}%`, background: STOCK_COLOR }} />
              </span>
            </td>
            <td className="number">{formatShare(row.estimated_share)}</td>
            <td className="number">{formatShare(row.stock_share)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function Analysis({ data }: { data: VacancyData }) {
  const findings = analyzeAge(data)
  const [taipei, newTaipei] = findings
  const max = Math.max(...findings.flatMap((f) => f.rows.flatMap((r) => [r.estimated_share, r.stock_share])))
  const highest = formatGroup(taipei.highestRate.group_name)
  const largest = formatGroup(taipei.largestShare.group_name)

  // 這幾段話成立的條件寫在 vacancy.test.ts，資料更新後測試沒過就要重寫
  const answer = [
    `不是。${formatPeriod(data.meta.latest_period)}，${taipei.city}與${newTaipei.city}低度使用比率最高的都是屋齡 ${highest}的住宅，`,
    `分別是 ${formatRate(taipei.highestRate.low_use_rate)} 與 ${formatRate(newTaipei.highestRate.low_use_rate)}。`,
    `但換算成宅數，這一組估計只占${taipei.city}低度使用住宅的 ${formatShare(taipei.highestRate.estimated_share)}，`,
    `占${newTaipei.city}的 ${formatShare(newTaipei.highestRate.estimated_share)}。`,
  ].join('')
  const reason = [
    `兩市占最多的都是屋齡${largest}的住宅，${taipei.city}約 ${formatShare(taipei.largestShare.estimated_share)}，`,
    `${newTaipei.city}約 ${formatShare(newTaipei.largestShare.estimated_share)}。這一組的比率並不突出。`,
    `${taipei.city}是 ${formatRate(taipei.largestShare.low_use_rate)}，比全市的 ${formatRate(taipei.cityRate)} 低。`,
    `${newTaipei.city}是 ${formatRate(newTaipei.largestShare.low_use_rate)}，和全市的 ${formatRate(newTaipei.cityRate)} 差不多。`,
    `它的宅數最多，是因為這個屋齡的住宅本來就最多，占${taipei.city}全部住宅的 ${formatShare(taipei.largestShare.stock_share)}、`,
    `${newTaipei.city}的 ${formatShare(newTaipei.largestShare.stock_share)}。`,
  ].join('')
  const comparison = [
    `兩種占比差最多的屋齡組，${taipei.city}是${formatGroup(taipei.widestGap.group_name)}，`,
    `占低度使用住宅的 ${formatShare(taipei.widestGap.estimated_share)}，占全部住宅的 ${formatShare(taipei.widestGap.stock_share)}。`,
    `${newTaipei.city}是 ${formatGroup(newTaipei.widestGap.group_name)}，`,
    `兩個數字分別是 ${formatShare(newTaipei.widestGap.estimated_share)} 與 ${formatShare(newTaipei.widestGap.stock_share)}。`,
    `只看比率會先注意到新房子，改看宅數，低度使用住宅最多的是屋齡${largest}的房子。`,
  ].join('')

  return (
    <article className="analysis">
      <h2>短分析：比率最高的屋齡，暗窗也最多嗎？</h2>
      <p>{answer}</p>
      <p>{reason}</p>

      <figure>
        <figcaption>
          <strong>各屋齡組占低度使用住宅與占全部住宅的比例</strong>
          <span className="legend">
            <span>
              <span className="swatch" style={{ background: MARK }} />
              占低度使用住宅（估算）
            </span>
            <span>
              <span className="swatch" style={{ background: STOCK_COLOR }} />
              占全部住宅
            </span>
          </span>
        </figcaption>
        <div className="panels">
          {findings.map((finding) => (
            <ShareChart key={finding.city} finding={finding} max={max} />
          ))}
        </div>
      </figure>

      <p>{comparison}</p>

      <h3>限制</h3>
      <ul>
        <li>官方只公布各屋齡組的比率。宅數與占比是用比率乘上同期的房屋稅籍住宅數估算的。</li>
        <li>{'這裡只看一期。屋齡 5 年以下的比率在不同期別之間變動很大，原因還沒有查到，所以不做跨期比較。'}</li>
        <li>官方沒有公布行政區的屋齡別資料，不能推論某一區的情況。</li>
        <li>用電資料看得出住宅用得少，看不出原因，也不能直接當成空屋。</li>
      </ul>
    </article>
  )
}
