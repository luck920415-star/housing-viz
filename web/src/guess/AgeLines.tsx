import { scaleLinear, scalePoint } from 'd3-scale'
import { line } from 'd3-shape'
import { useState } from 'react'
import { useWidth } from '../useWidth'
import { separate } from '../vacancy/separate'
import type { AgeRow } from './data'

const HEIGHT = 280
const MARGIN = { top: 16, right: 70, bottom: 34, left: 36 }
const TYPE_COLORS: Record<string, string> = { 公寓: '#e76624', 華廈: '#338ced', 住宅大樓: '#9283e8' }

type Props = {
  title: string
  note: string
  rows: AgeRow[]
  value: (row: AgeRow) => number | null
  format: (value: number) => string
  /** 比較的基準線，例如 1 倍 */
  reference?: number
}

/** 「未滿 5 年」寫成「<5」，座標軸才放得下 */
function shortName(name: string): string {
  if (name.startsWith('未滿')) return `<${name.replace(/\D/g, '')}`
  if (name.endsWith('以上')) return `${name.replace(/\D/g, '')}+`
  return name.replace(' 到 ', '–').replace(' 年', '')
}

export function AgeLines({ title, note, rows, value, format, reference }: Props) {
  const [ref, width] = useWidth()
  const [active, setActive] = useState<string | null>(null)

  const groups = [...new Map(rows.map((row) => [row.group_order, row.group_name])).entries()]
    .sort(([a], [b]) => a - b)
    .map(([, name]) => name)
  const series = Object.keys(TYPE_COLORS).map((type) => ({
    type,
    points: rows.flatMap((row) => {
      const y = row.home_type === type ? value(row) : null
      return y === null ? [] : [{ group: row.group_name, y, count: row.sale_count }]
    }),
  }))
  const values = series.flatMap((s) => s.points.map((point) => point.y))
  const y = scaleLinear([Math.min(...values), Math.max(...values)], [HEIGHT - MARGIN.bottom, MARGIN.top]).nice(4)
  const x = scalePoint(groups, [MARGIN.left + 12, Math.max(width - MARGIN.right, MARGIN.left + 60)])
  const path = line<{ group: string; y: number }>((point) => x(point.group)!, (point) => y(point.y))
  const labels = separate(
    series.map((s) => y(s.points.at(-1)!.y)),
    17,
  )

  return (
    <div className="age-lines">
      <h3>{title}</h3>
      <p>{note}</p>
      <div ref={ref} className="plot" onPointerLeave={() => setActive(null)}>
        {width > 0 && (
          <svg width={width} height={HEIGHT} role="img" aria-label={`${title}，數字見下方表格`}>
            {y.ticks(4).map((tick) => (
              <g key={tick}>
                <line className="grid" x1={MARGIN.left} x2={width - MARGIN.right} y1={y(tick)} y2={y(tick)} />
                <text className="axis" x={MARGIN.left - 8} y={y(tick)} dy="0.32em" textAnchor="end">
                  {format(tick)}
                </text>
              </g>
            ))}
            {reference !== undefined && (
              <line className="base" x1={MARGIN.left} x2={width - MARGIN.right} y1={y(reference)} y2={y(reference)} />
            )}
            {active && <line className="crosshair" x1={x(active)} x2={x(active)} y1={MARGIN.top} y2={HEIGHT - MARGIN.bottom} />}
            {groups.map((group) => (
              <text key={group} className="axis" x={x(group)} y={HEIGHT - 12} textAnchor="middle">
                {shortName(group)}
              </text>
            ))}
            {series.map(({ type, points }, i) => (
              <g key={type}>
                <path d={path(points) ?? ''} fill="none" stroke={TYPE_COLORS[type]} strokeWidth={2} />
                {points.map((point) => (
                  <circle key={point.group} cx={x(point.group)} cy={y(point.y)} r={4.5} fill={TYPE_COLORS[type]} />
                ))}
                <text className="line-label" x={width - MARGIN.right + 12} y={labels[i]} dy="0.32em">
                  {type}
                </text>
              </g>
            ))}
            {groups.map((group) => (
              <rect
                key={group}
                x={x(group)! - x.step() / 2}
                y={0}
                width={x.step()}
                height={HEIGHT}
                fill="transparent"
                onPointerEnter={() => setActive(group)}
                onPointerDown={() => setActive(group)}
              />
            ))}
          </svg>
        )}
        {active && (
          <div className="tooltip" style={{ left: Math.min(Math.max(x(active)!, 110), width - 110), top: 0 }}>
            <strong>{/^\d/.test(active) ? `屋齡 ${active}` : `屋齡${active}`}</strong>
            <dl>
              {series.map(({ type, points }) => {
                const point = points.find((p) => p.group === active)
                return (
                  <div key={type} className="tooltip-row">
                    <dt>
                      <span className="swatch" style={{ background: TYPE_COLORS[type] }} />
                      {type}
                    </dt>
                    <dd>{point ? `${format(point.y)}（${point.count.toLocaleString()} 筆）` : '不到 10 筆'}</dd>
                  </div>
                )
              })}
            </dl>
          </div>
        )}
      </div>
    </div>
  )
}
