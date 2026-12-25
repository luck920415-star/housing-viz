import { scaleLinear } from 'd3-scale'
import { AgeLines } from './AgeLines'
import { answer, limits } from './analysisText'
import type { AgeDistrictRow, AgeRow } from './data'
import { formatQuarters } from './format'

const YOUNGER_COLOR = '#6b78ab'
const OLDER_COLOR = '#e76624'

type Props = { rows: AgeRow[]; districts: AgeDistrictRow[]; period: [string, string] }

export function AgeAnalysis({ rows, districts, period }: Props) {
  const written = answer.length > 0
  if (!written && !import.meta.env.DEV) return null
  return (
    <article className="analysis">
      <h2>短分析：老房子每坪一定比較便宜嗎？</h2>
      {!written && <p className="draft">文字還沒有寫，這一節只在本機預覽顯示。請編輯 analysisText.ts。</p>}
      {answer.map((paragraph) => (
        <p key={paragraph}>{paragraph}</p>
      ))}

      <figure>
        <figcaption>
          <strong>屋齡與每坪單價</strong>
          <p>{`${formatQuarters(period)}的成交，橫軸是交易時的屋齡（年），不到 10 筆的組別不顯示。`}</p>
        </figcaption>
        <div className="panels">
          <AgeLines
            title="單價中位數（萬元／坪）"
            note="沒有考慮行政區"
            rows={rows}
            value={(row) => row.median_price}
            format={(value) => String(value)}
          />
          <AgeLines
            title="和同區同型態相比（倍）"
            note="虛線是同區同型態的中位數"
            rows={rows}
            value={(row) => row.median_ratio}
            format={(value) => value.toFixed(2)}
            reference={1}
          />
        </div>
        <AgeTable rows={rows} />
      </figure>

      <DistrictGaps rows={districts} period={period} />

      {limits.length > 0 && (
        <>
          <h3>限制</h3>
          <ul>
            {limits.map((limit) => (
              <li key={limit}>{limit}</li>
            ))}
          </ul>
        </>
      )}
    </article>
  )
}

function AgeTable({ rows }: { rows: AgeRow[] }) {
  return (
    <details className="table-view">
      <summary>看表格</summary>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">型態</th>
              <th scope="col">屋齡</th>
              <th scope="col" className="number">
                筆數
              </th>
              <th scope="col" className="number">
                單價中位數
              </th>
              <th scope="col" className="number">
                和同區同型態相比
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.home_type}${row.group_order}`}>
                <td>{row.home_type}</td>
                <td>{row.group_name}</td>
                <td className="number">{row.sale_count.toLocaleString()}</td>
                <td className="number">{row.median_price === null ? '－' : `${row.median_price.toFixed(1)} 萬`}</td>
                <td className="number">{row.median_ratio === null ? '－' : `${row.median_ratio.toFixed(3)} 倍`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

function DistrictGaps({ rows, period }: { rows: AgeDistrictRow[]; period: [string, string] }) {
  const compared = rows.flatMap((row) =>
    row.gap_percent === null || row.younger_price === null || row.older_price === null
      ? []
      : [{ district: row.district, younger: row.younger_price, older: row.older_price, gap: row.gap_percent }],
  )
  compared.sort((a, b) => b.gap - a.gap)
  const skipped = rows.filter((row) => row.gap_percent === null).map((row) => row.district)
  const prices = compared.flatMap((row) => [row.younger, row.older])
  const scale = scaleLinear([Math.min(...prices), Math.max(...prices)], [2, 98])

  return (
    <figure>
      <figcaption>
        <strong>各區公寓的單價中位數，屋齡 40 到 50 年與 50 年以上</strong>
        <p>
          {`${formatQuarters(period)}，依差距由大到小排列。`}
          {skipped.length > 0 && `${skipped.join('、')}有一組不到 10 筆，沒有列入。`}
        </p>
        <span className="legend">
          <span>
            <span className="swatch round" style={{ background: YOUNGER_COLOR }} />
            40 到 50 年
          </span>
          <span>
            <span className="swatch round" style={{ background: OLDER_COLOR }} />
            50 年以上
          </span>
        </span>
      </figcaption>
      <table className="price-line gaps">
        <thead>
          <tr>
            <th scope="col">行政區</th>
            <th scope="col">
              <span className="visually-hidden">兩組單價的位置</span>
            </th>
            <th scope="col" className="number">
              40–50 年
            </th>
            <th scope="col" className="number">
              50 年以上
            </th>
            <th scope="col" className="number">
              差距
            </th>
          </tr>
        </thead>
        <tbody>
          {compared.map((row) => (
            <tr key={row.district}>
              <th scope="row">{row.district}</th>
              <td className="dot-cell" aria-hidden="true">
                <span className="dot-track">
                  <span
                    className="gap-line"
                    style={{
                      left: `${scale(Math.min(row.younger, row.older))}%`,
                      width: `${Math.abs(scale(row.older) - scale(row.younger))}%`,
                      background: YOUNGER_COLOR,
                    }}
                  />
                  <span className="dot" style={{ left: `${scale(row.younger)}%`, background: YOUNGER_COLOR }} />
                  <span className="dot" style={{ left: `${scale(row.older)}%`, background: OLDER_COLOR }} />
                </span>
              </td>
              <td className="number">{row.younger.toFixed(1)}</td>
              <td className="number">{row.older.toFixed(1)}</td>
              <td className="number">{`${row.gap > 0 ? '+' : row.gap < 0 ? '−' : ''}${Math.abs(row.gap).toFixed(1)}%`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  )
}
