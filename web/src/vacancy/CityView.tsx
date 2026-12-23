import { useEffect, useMemo, useRef, useState } from 'react'
import { useWidth } from '../useWidth'
import { buildBlock, type Block } from './city/buildings'
import { blockSize, COLORS, drawBlock, prepareCanvas, type Cell } from './city/draw'
import { layoutBlocks } from './city/layout'
import type { District, Measure } from './data'
import { formatHomes, formatMeasure, formatRate } from './format'

/** 和 vacancy.css 的 .block-label 高度一致 */
const LABEL_HEIGHT = 54
const LABEL_WIDTH = 74
/** 由大到小試，選放得進目標高度的最大窗戶 */
const CELLS: Cell[] = [
  { width: 7, height: 9 },
  { width: 6, height: 8 },
  { width: 5, height: 7 },
  { width: 5, height: 6 },
  { width: 4, height: 5 },
  { width: 3, height: 4 },
]
/** 畫面高度最多是寬度的幾倍 */
const MAX_RATIO = 0.95

type Props = {
  districts: District[]
  measure: Measure
  selected: string[]
  onSelect: (id: string) => void
}

function arrange(districts: District[], blocks: Map<string, Block>, width: number) {
  let result = null
  for (const cell of CELLS) {
    const items = districts.map((district) => {
      const size = blockSize(blocks.get(district.id)!, cell)
      return {
        id: district.id,
        lon: district.lon,
        lat: district.lat,
        width: Math.max(LABEL_WIDTH, size.width),
        height: size.height + LABEL_HEIGHT,
      }
    })
    if (items.some((item) => item.width > width)) continue
    result = { cell, ...layoutBlocks(items, width) }
    if (result.height <= width * MAX_RATIO) break
  }
  return result
}

export function CityView({ districts, measure, selected, onSelect }: Props) {
  const [containerRef, width] = useWidth()
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [hovered, setHovered] = useState<string | null>(null)

  const blocks = useMemo(
    () =>
      new Map(
        districts.map((d) => [d.id, buildBlock(d.id, d.windows_total, d.windows_dark)] as const),
      ),
    [districts],
  )
  const layout = useMemo(
    () => (width > 0 ? arrange(districts, blocks, width) : null),
    [districts, blocks, width],
  )

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || !layout) return
    const context = prepareCanvas(canvas, width, layout.height)
    if (!context) return
    // 每一排畫一條街
    context.fillStyle = COLORS.street
    for (const ground of new Set(layout.items.map((item) => item.y + item.height - LABEL_HEIGHT))) {
      context.fillRect(0, Math.round(ground), width, 1)
    }
    for (const item of layout.items) {
      const block = blocks.get(item.id)!
      const size = blockSize(block, layout.cell)
      drawBlock(context, block, layout.cell, Math.round(item.x + (item.width - size.width) / 2), Math.round(item.y))
    }
  }, [layout, blocks, width])

  const byId = new Map(districts.map((district) => [district.id, district]))
  const active = hovered ? layout?.items.find((item) => item.id === hovered) : undefined
  const activeDistrict = hovered ? byId.get(hovered) : undefined

  return (
    <div className="city" ref={containerRef} style={{ height: layout?.height }}>
      <canvas ref={canvasRef} aria-hidden="true" />
      {layout?.items.map((item) => {
        const district = byId.get(item.id)
        if (!district) return null
        const order = selected.indexOf(item.id)
        return (
          <button
            key={item.id}
            type="button"
            className="block"
            aria-pressed={order >= 0}
            aria-label={`${item.id}，低度使用比率 ${formatRate(district.low_use_rate)}，${formatHomes(district.low_use_homes)}`}
            style={{ left: item.x, top: item.y, width: item.width, height: item.height }}
            onClick={() => onSelect(item.id)}
            onMouseEnter={() => setHovered(item.id)}
            onMouseLeave={() => setHovered(null)}
            onFocus={() => setHovered(item.id)}
            onBlur={() => setHovered(null)}
          >
            <span className="block-label">
              <span className="block-name">{district.district}</span>
              <span className="block-value">{formatMeasure(district, measure)}</span>
              <span className="block-other">
                {formatMeasure(district, measure === 'rate' ? 'homes' : 'rate')}
              </span>
            </span>
          </button>
        )
      })}
      {active && activeDistrict && (
        <div
          className="tooltip"
          style={{
            left: Math.min(Math.max(active.x + active.width / 2, 110), width - 110),
            top: active.y + active.height + 6,
          }}
        >
          <DistrictFacts district={activeDistrict} />
        </div>
      )}
    </div>
  )
}

/** 滑過街區、地圖與排行時共用的說明 */
export function DistrictFacts({ district }: { district: District }) {
  return (
    <>
      <strong>{district.id}</strong>
      <dl>
        <dt>低度使用比率</dt>
        <dd>{formatRate(district.low_use_rate)}</dd>
        <dt>低度使用宅數</dt>
        <dd>{formatHomes(district.low_use_homes)}</dd>
        <dt>住宅總數</dt>
        <dd>{formatHomes(district.housing_stock)}</dd>
      </dl>
    </>
  )
}
