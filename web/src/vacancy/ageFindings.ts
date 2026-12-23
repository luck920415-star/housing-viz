import type { AgeRow, VacancyData } from './data'

export type CityFinding = {
  city: string
  cityRate: number
  rows: AgeRow[]
  /** 比率最高的屋齡組 */
  highestRate: AgeRow
  /** 估算宅數占比最高的屋齡組 */
  largestShare: AgeRow
  /** 低度使用占比和住宅占比差最多的屋齡組 */
  widestGap: AgeRow
}

function maxBy<T>(items: T[], value: (item: T) => number): T {
  return items.reduce((best, item) => (value(item) > value(best) ? item : best))
}

/** 短分析用到的數字全部從資料算出來。文字成立的條件寫在 vacancy.test.ts */
export function analyzeAge(data: Pick<VacancyData, 'age' | 'trend' | 'meta'>): CityFinding[] {
  return data.meta.cities.map((city) => {
    const rows = data.age.filter((row) => row.city === city)
    const latest = data.trend.find((r) => r.city === city && r.period === data.meta.latest_period)!
    return {
      city,
      cityRate: latest.low_use_rate,
      rows,
      highestRate: maxBy(rows, (row) => row.low_use_rate),
      largestShare: maxBy(rows, (row) => row.estimated_share),
      widestGap: maxBy(rows, (row) => Math.abs(row.estimated_share - row.stock_share)),
    }
  })
}
