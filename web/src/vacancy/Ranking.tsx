import { MARK } from './colors'
import type { District, Measure } from './data'
import { formatNumber, formatRate } from './format'

type Props = {
  districts: District[]
  measure: Measure
  nationRate: number
  selected: string[]
  onSelect: (id: string) => void
}

/** 行政區排行，同時也是地圖與街區的文字版資料表 */
export function Ranking({ districts, measure, nationRate, selected, onSelect }: Props) {
  const valueOf = (d: District) => (measure === 'rate' ? d.low_use_rate : d.low_use_homes)
  const sorted = [...districts].sort((a, b) => valueOf(b) - valueOf(a))
  const max = Math.max(...sorted.map(valueOf), measure === 'rate' ? nationRate : 0)
  const nation = `${(nationRate / max) * 100}%`

  return (
    <div className="ranking" data-measure={measure}>
      <div className="rank-row rank-head" aria-hidden="true">
        <span>行政區</span>
        <span className="rank-track">
          {measure === 'rate' && (
            <span className="rank-nation-label" style={{ left: nation }}>
              全國 {formatRate(nationRate)}
            </span>
          )}
        </span>
        <span className="number">比率</span>
        <span className="number">宅數</span>
      </div>
      <ol>
        {sorted.map((district) => (
          <li key={district.id}>
            <button
              type="button"
              className="rank-row"
              aria-pressed={selected.includes(district.id)}
              onClick={() => onSelect(district.id)}
            >
              <span className="rank-name">{district.district}</span>
              <span className="rank-track">
                <span
                  className="bar"
                  style={{ width: `${(valueOf(district) / max) * 100}%`, background: MARK }}
                />
                {measure === 'rate' && <span className="reference" style={{ left: nation }} />}
              </span>
              <span className="number rate">{formatRate(district.low_use_rate)}</span>
              <span className="number homes">{formatNumber(district.low_use_homes)}</span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  )
}
