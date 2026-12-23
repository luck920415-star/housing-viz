/** 把一個行政區的窗戶排成幾棟高低不同的大樓。排法只是示意，窗戶總數與暗窗數才是資料。 */

export type Window = { column: number; row: number; dark: boolean }
export type Tower = { column: number; columns: number; rows: number }
export type Block = { columns: number; rows: number; towers: Tower[]; windows: Window[] }

const MIN_TOWER = 4
const MAX_TOWER = 9
const GAP = 1
/** 大樓高度在平均值上下變動的幅度 */
const HEIGHT_VARIATION = 0.35

/** 同一個行政區每次都要排出一樣的畫面，所以用名稱當亂數種子 */
export function createRandom(seed: string): () => number {
  let state = 2166136261
  for (const character of seed) {
    state = Math.imul(state ^ character.codePointAt(0)!, 16777619)
  }
  return () => {
    state = (state + 0x6d2b79f5) | 0
    let value = Math.imul(state ^ (state >>> 15), 1 | state)
    value = (value + Math.imul(value ^ (value >>> 7), 61 | value)) ^ value
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296
  }
}

function splitColumns(total: number, random: () => number): number[] {
  const widths: number[] = []
  let left = total
  while (left > MAX_TOWER) {
    // 剩下的寬度要留得下一棟最窄的大樓
    const largest = Math.min(MAX_TOWER, left - GAP - MIN_TOWER)
    const width = MIN_TOWER + Math.floor(random() * (largest - MIN_TOWER + 1))
    widths.push(width)
    left -= width + GAP
  }
  widths.push(left)
  return widths
}

export function buildBlock(seed: string, total: number, dark: number, aspect = 1.1): Block {
  const random = createRandom(seed)
  // 樓與樓之間有空隙，所以寬度多抓一些
  const columns = Math.max(3, Math.round(Math.sqrt(total * aspect * 1.15)))
  const widths = splitColumns(columns, random)
  const usable = widths.reduce((sum, width) => sum + width, 0)
  const average = total / usable

  const heights = widths.map(() =>
    Math.max(1, Math.floor(average * (1 - HEIGHT_VARIATION + random() * HEIGHT_VARIATION * 2))),
  )
  const placed = () => heights.reduce((sum, height, i) => sum + height * widths[i], 0)

  // 先把樓層加減到剛好放得下，最後一棟的頂樓可能不滿
  while (placed() > total) {
    heights[heights.indexOf(Math.max(...heights))] -= 1
  }
  while (total - placed() >= Math.min(...widths)) {
    const room = total - placed()
    const options = widths.map((_, i) => i).filter((i) => widths[i] <= room)
    heights[options[Math.floor(random() * options.length)]] += 1
  }
  const leftover = total - placed()
  const top = Math.floor(random() * widths.length)

  const towers: Tower[] = []
  const cells: { column: number; row: number }[] = []
  let column = 0
  widths.forEach((width, i) => {
    const rows = heights[i] + (i === top && leftover > 0 ? 1 : 0)
    towers.push({ column, columns: width, rows })
    for (let row = 0; row < heights[i]; row += 1) {
      for (let x = 0; x < width; x += 1) cells.push({ column: column + x, row })
    }
    if (i === top) {
      for (let x = 0; x < leftover; x += 1) cells.push({ column: column + x, row: heights[i] })
    }
    column += width + GAP
  })

  // 隨機挑出暗窗
  const order = cells.map((_, i) => i)
  for (let i = 0; i < dark; i += 1) {
    const j = i + Math.floor(random() * (order.length - i))
    ;[order[i], order[j]] = [order[j], order[i]]
  }
  const darkCells = new Set(order.slice(0, dark))

  return {
    columns,
    rows: Math.max(...towers.map((tower) => tower.rows)),
    towers,
    windows: cells.map((cell, i) => ({ ...cell, dark: darkCells.has(i) })),
  }
}
