import { useEffect, useMemo, useRef } from 'react'
import { useWidth } from '../useWidth'
import { buildBlock } from './city/buildings'
import { blockSize, drawBlock, prepareCanvas, type Cell } from './city/draw'
import type { District } from './data'

const CELLS: Cell[] = [
  { width: 8, height: 10 },
  { width: 7, height: 9 },
  { width: 6, height: 8 },
  { width: 5, height: 6 },
  { width: 4, height: 5 },
  { width: 3, height: 4 },
]
const MAX_HEIGHT = 300

type Props = {
  district: District
  /** 和這些行政區用同樣大小的窗戶，並排時街區大小才能直接比較 */
  sameScaleAs?: District[]
}

export function SingleBlock({ district, sameScaleAs = [] }: Props) {
  const [ref, width] = useWidth()
  const canvasRef = useRef<HTMLCanvasElement>(null)

  const block = useMemo(
    () => buildBlock(district.id, district.windows_total, district.windows_dark),
    [district],
  )
  const scaleBlocks = useMemo(
    () => [district, ...sameScaleAs].map((d) => buildBlock(d.id, d.windows_total, d.windows_dark)),
    [district, sameScaleAs],
  )

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || width === 0) return
    const fits = (cell: Cell) =>
      scaleBlocks.every((b) => {
        const size = blockSize(b, cell)
        return size.width <= width && size.height <= MAX_HEIGHT
      })
    const cell = CELLS.find(fits) ?? CELLS[CELLS.length - 1]
    const height = Math.max(...scaleBlocks.map((b) => blockSize(b, cell).height))
    const size = blockSize(block, cell)
    const context = prepareCanvas(canvas, width, height)
    if (!context) return
    drawBlock(context, block, cell, Math.round((width - size.width) / 2), height - size.height)
  }, [block, scaleBlocks, width])

  return (
    <div ref={ref} className="single-block">
      <canvas
        ref={canvasRef}
        role="img"
        aria-label={`${district.id}共 ${district.windows_total} 扇窗，其中 ${district.windows_dark} 扇是暗的`}
      />
    </div>
  )
}
