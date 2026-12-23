import { scaleLinear } from 'd3-scale'
import { line } from 'd3-shape'
import { useState, type PointerEvent } from 'react'
import { useWidth } from '../useWidth'
import { cityColor, NATION_COLOR, SURFACE } from './colors'
import { NATION, type TrendRow, type VacancyData } from './data'
import { formatHomes, formatRate } from './format'
import { separate } from './separate'

const HEIGHT = 280
const MARGIN = { top: 16, right: 108, bottom: 28, left: 40 }
const LABEL_GAP = 18

type Series = { city: string; color: string; dashed: boolean; rows: TrendRow[] }

export function TrendChart({ data }: { data: VacancyData }) {
  const [ref, width] = useWidth()
  const latestHalf = Number(data.meta.latest_period.split('H')[1])
  const [half, setHalf] = useState(latestHalf)
  const [year, setYear] = useState<number | null>(null)

  const series: Series[] = [NATION, ...data.meta.cities].map((city) => ({
    city,
    color: city === NATION ? NATION_COLOR : cityColor(data.meta.cities, city),
    dashed: city === NATION,
    rows: data.trend
      .filter((row) => row.city === city && row.half === half)
      .sort((a, b) => a.year - b.year),
  }))
  const years = series[0].rows.map((row) => row.year)
  const maxRate = Math.max(...data.trend.map((row) => row.low_use_rate))

  const x = scaleLinear()
    .domain([years[0], years[years.length - 1]])
    .range([MARGIN.left, Math.max(MARGIN.left + 1, width - MARGIN.right)])
  // 從 0 開始，才不會把小變化放大
  const y = scaleLinear()
    .domain([0, maxRate])
    .nice(4)
    .range([HEIGHT - MARGIN.bottom, MARGIN.top])
  const path = line<TrendRow>()
    .x((row) => x(row.year))
    .y((row) => y(row.low_use_rate))

  const ends = series.map((s) => s.rows[s.rows.length - 1])
  const labelY = separate(ends.map((row) => y(row.low_use_rate)), LABEL_GAP)

  const pickYear = (event: PointerEvent<SVGSVGElement>) => {
    const position = event.clientX - event.currentTarget.getBoundingClientRect().left
    setYear(years.reduce((best, item) => (Math.abs(x(item) - position) < Math.abs(x(best) - position) ? item : best)))
  }

  return (
    <div>
      <div className="segmented" role="group" aria-label="選擇半年">
        {[1, 2].map((value) => (
          <button key={value} type="button" aria-pressed={half === value} onClick={() => setHalf(value)}>
            {value === 1 ? '歷年上半年' : '歷年下半年'}
          </button>
        ))}
      </div>
      <div className="trend" ref={ref}>
        {width > 0 && (
          <svg
            width={width}
            height={HEIGHT}
            role="img"
            aria-label={`${years[0]} 年到 ${years[years.length - 1]} 年${half === 1 ? '上' : '下'}半年的低度使用比率折線圖，數字列在下方資料表`}
            onPointerMove={pickYear}
            onPointerDown={pickYear}
            onPointerLeave={() => setYear(null)}
          >
            {y.ticks(4).map((tick) => (
              <g key={tick}>
                <line className="grid" x1={MARGIN.left} x2={width - MARGIN.right} y1={y(tick)} y2={y(tick)} />
                <text className="axis" x={MARGIN.left - 8} y={y(tick)} dy="0.32em" textAnchor="end">
                  {tick}%
                </text>
              </g>
            ))}
            {years.map((item) => (
              <text className="axis" key={item} x={x(item)} y={HEIGHT - 8} textAnchor="middle">
                {item}
              </text>
            ))}
            {year !== null && (
              <line className="crosshair" x1={x(year)} x2={x(year)} y1={MARGIN.top} y2={HEIGHT - MARGIN.bottom} />
            )}
            {series.map((s, i) => (
              <g key={s.city}>
                <path
                  d={path(s.rows) ?? undefined}
                  fill="none"
                  stroke={s.color}
                  strokeWidth={s.dashed ? 1.5 : 2}
                  strokeDasharray={s.dashed ? '6 4' : undefined}
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
                {s.rows
                  .filter((row) => row.year === (year ?? years[years.length - 1]))
                  .map((row) => (
                    <circle
                      key={row.period}
                      cx={x(row.year)}
                      cy={y(row.low_use_rate)}
                      r={4.5}
                      fill={s.color}
                      stroke={SURFACE}
                      strokeWidth={2}
                    />
                  ))}
                <text className="line-label" x={width - MARGIN.right + 12} y={labelY[i]} dy="0.32em">
                  {s.city} {formatRate(ends[i].low_use_rate)}
                </text>
              </g>
            ))}
          </svg>
        )}
        {year !== null && (
          <div
            className="tooltip"
            style={{ left: Math.min(Math.max(x(year), 130), width - 130), top: HEIGHT - MARGIN.bottom + 4 }}
          >
            <strong>
              {year} 年{half === 1 ? '上' : '下'}半年
            </strong>
            <dl>
              {series.map((s) => {
                const row = s.rows.find((item) => item.year === year)
                if (!row) return null
                return (
                  <div key={s.city} className="tooltip-row">
                    <dt>
                      <span className="swatch" style={{ background: s.color }} />
                      {s.city}
                    </dt>
                    <dd>
                      {formatRate(row.low_use_rate)}，{formatHomes(row.low_use_homes)}
                    </dd>
                  </div>
                )
              })}
            </dl>
          </div>
        )}
      </div>
      <details className="table-view">
        <summary>看數字</summary>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">年度</th>
                {series.map((s) => (
                  <th scope="col" className="number" key={s.city}>
                    {s.city}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {years.map((item, i) => (
                <tr key={item}>
                  <th scope="row">{item} 年</th>
                  {series.map((s) => (
                    <td className="number" key={s.city}>
                      {formatRate(s.rows[i].low_use_rate)}
                      <small>{formatHomes(s.rows[i].low_use_homes)}</small>
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  )
}
