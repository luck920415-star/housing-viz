import type { District, Measure } from './data'

const integer = new Intl.NumberFormat('zh-TW')

export function formatHomes(value: number): string {
  return `${integer.format(value)} 宅`
}

export function formatNumber(value: number): string {
  return integer.format(value)
}

export function formatRate(value: number): string {
  return `${value.toFixed(2)}%`
}

export function formatMeasure(district: District, measure: Measure): string {
  return measure === 'rate' ? formatRate(district.low_use_rate) : formatHomes(district.low_use_homes)
}

/** 114H2 → 114 年下半年 */
export function formatPeriod(period: string): string {
  const [year, half] = period.split('H')
  return `${year} 年${half === '1' ? '上' : '下'}半年`
}

export function formatShare(value: number): string {
  return `${value.toFixed(1)}%`
}

/** 超過40~50年 → 超過 40～50 年 */
export function formatGroup(name: string): string {
  return name.replace('~', '～').replace(/[\d～]+/, ' $& ').trim()
}
