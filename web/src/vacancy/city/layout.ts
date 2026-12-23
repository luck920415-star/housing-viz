/**
 * 依大致的地理位置排列街區。
 * 由北到南切成幾排，每一排由西到東，同一排的大樓站在同一條街上。
 */

export type LayoutItem = { id: string; lon: number; lat: number; width: number; height: number }
export type Placed = { id: string; x: number; y: number; width: number; height: number }
export type Layout = { items: Placed[]; height: number }

const GAP_X = 16
const GAP_Y = 26
/** 左右位置有多少依照經度，其餘平均分散。只看經度時，市中心會擠成一團 */
const LONGITUDE_WEIGHT = 0.35

/** 緯度相近的放同一排，每排都要放得進畫面，並讓總高度最小 */
export function splitRows(items: LayoutItem[], width: number): LayoutItem[][] {
  const sorted = [...items].sort((a, b) => b.lat - a.lat)
  // best[n]：前 n 個街區排好時的最小高度，start[n]：最後一排從哪裡開始
  const best = [0]
  const start = [0]
  for (let end = 1; end <= sorted.length; end += 1) {
    best[end] = Infinity
    let rowWidth = -GAP_X
    let rowHeight = 0
    for (let first = end - 1; first >= 0; first -= 1) {
      rowWidth += sorted[first].width + GAP_X
      rowHeight = Math.max(rowHeight, sorted[first].height)
      // 一排只有一個街區時，再寬也只能放
      if (rowWidth > width && first < end - 1) break
      const total = best[first] + rowHeight + GAP_Y
      if (total < best[end]) {
        best[end] = total
        start[end] = first
      }
    }
  }
  const rows: LayoutItem[][] = []
  for (let end = sorted.length; end > 0; end = start[end]) rows.unshift(sorted.slice(start[end], end))
  return rows
}

function placeRow(row: LayoutItem[], width: number, west: number, east: number): number[] {
  const free = width - row.reduce((sum, item) => sum + item.width, 0)
  let used = 0
  const wanted = row.map((item, i) => {
    const even = used + (free * (i + 0.5)) / row.length
    used += item.width
    const position = (item.lon - west) / (east - west || 1)
    return even * (1 - LONGITUDE_WEIGHT) + position * (width - item.width) * LONGITUDE_WEIGHT
  })
  // 先由左往右、再由右往左，把重疊的推開
  const xs = [...wanted]
  for (let i = 1; i < row.length; i += 1) {
    xs[i] = Math.max(xs[i], xs[i - 1] + row[i - 1].width + GAP_X)
  }
  xs[row.length - 1] = Math.min(xs[row.length - 1], width - row[row.length - 1].width)
  for (let i = row.length - 2; i >= 0; i -= 1) {
    xs[i] = Math.min(xs[i], xs[i + 1] - row[i].width - GAP_X)
  }
  return xs
}

export function layoutBlocks(items: LayoutItem[], width: number): Layout {
  const west = Math.min(...items.map((item) => item.lon))
  const east = Math.max(...items.map((item) => item.lon))
  const placed: Placed[] = []
  let top = 0
  for (const row of splitRows(items, width)) {
    row.sort((a, b) => a.lon - b.lon)
    const xs = placeRow(row, width, west, east)
    const height = Math.max(...row.map((item) => item.height))
    row.forEach((item, i) => {
      placed.push({
        id: item.id,
        x: xs[i],
        y: top + height - item.height,
        width: item.width,
        height: item.height,
      })
    })
    top += height + GAP_Y
  }
  return { items: placed, height: Math.max(0, top - GAP_Y) }
}
