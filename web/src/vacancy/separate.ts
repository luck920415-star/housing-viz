/** 線尾的標籤太近時上下推開，免得疊在一起 */
export function separate(positions: number[], gap: number): number[] {
  const order = positions.map((_, i) => i).sort((a, b) => positions[a] - positions[b])
  const result = [...positions]
  for (let k = 1; k < order.length; k += 1) {
    const overlap = gap - (result[order[k]] - result[order[k - 1]])
    if (overlap > 0) {
      result[order[k - 1]] -= overlap / 2
      result[order[k]] += overlap / 2
    }
  }
  return result
}
