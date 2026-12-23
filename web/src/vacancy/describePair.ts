import type { District } from './data'

/** 用一句話說明兩區比率與宅數的差異，內容完全由資料決定 */
export function describePair(a: District, b: District): string {
  if (a.id === b.id) return '兩邊選了同一區，換一區就能比較。'
  const higherRate = a.low_use_rate >= b.low_use_rate ? a : b
  const moreHomes = a.low_use_homes >= b.low_use_homes ? a : b
  if (higherRate.id === moreHomes.id) {
    return `${higherRate.district}的低度使用比率較高，低度使用宅數也較多。`
  }
  return `${higherRate.district}的低度使用比率較高，但低度使用宅數是${moreHomes.district}較多，因為${moreHomes.district}的住宅總數較多。`
}
