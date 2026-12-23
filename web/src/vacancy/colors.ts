import type { Measure } from './data'

/** 比率的分級，兩市共用。界線是整數，最後一級沒有上限 */
export const RATE_BREAKS = [5, 7, 10, 20]
export const RATE_COLORS = ['#52479f', '#6f60ca', '#9283e8', '#b9aef8', '#e2ddff']

export const SURFACE = '#141b33'
export const NEUTRAL_AREA = '#2b3561'
export const MARK = '#9283e8'

/** 縣市固定用同一個顏色，篩選時不會改變。依 meta.cities 的順序取用 */
const CITY_COLORS = ['#338ced', '#e76624']
export const NATION_COLOR = '#b4bdd6'

export function cityColor(cities: string[], city: string): string {
  return CITY_COLORS[cities.indexOf(city)] ?? NATION_COLOR
}

export function rateColor(rate: number): string {
  const level = RATE_BREAKS.filter((limit) => rate >= limit).length
  return RATE_COLORS[level]
}

export function rateLabels(): string[] {
  return RATE_COLORS.map((_, i) => {
    if (i === 0) return `未滿 ${RATE_BREAKS[0]}%`
    if (i === RATE_BREAKS.length) return `${RATE_BREAKS[i - 1]}% 以上`
    return `${RATE_BREAKS[i - 1]}～${RATE_BREAKS[i]}%`
  })
}

export function measureName(measure: Measure): string {
  return measure === 'rate' ? '低度使用比率' : '低度使用宅數'
}
