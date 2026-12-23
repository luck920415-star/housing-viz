import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { analyzeAge } from './ageFindings'
import { joinDistricts, type AgeRow, type DistrictCollection, type LatestRow, type Meta, type TrendRow } from './data'
import { describePair } from './describePair'
import { separate } from './separate'

const read = <T,>(name: string): T =>
  JSON.parse(readFileSync(new URL(`../../../data/processed/vacancy/${name}`, import.meta.url), 'utf-8'))

const [taipei, newTaipei] = analyzeAge({
  meta: read<Meta>('meta.json'),
  age: read<AgeRow[]>('age.json'),
  trend: read<TrendRow[]>('trend.json'),
})

// 短分析的文字是照 114 下半年的結果寫的。更新資料後這裡沒過，代表文章要重寫
describe('短分析的說法和資料一致', () => {
  it('兩市比率最高的都是同一個屋齡組，而且不是占比最高的那一組', () => {
    expect(taipei.highestRate.group_order).toBe(newTaipei.highestRate.group_order)
    expect(taipei.largestShare.group_order).toBe(newTaipei.largestShare.group_order)
    expect(taipei.highestRate.group_order).not.toBe(taipei.largestShare.group_order)
  })

  it('占比最高的屋齡組，臺北市的比率低於全市、新北市接近全市', () => {
    expect(taipei.largestShare.low_use_rate).toBeLessThan(taipei.cityRate)
    expect(Math.abs(newTaipei.largestShare.low_use_rate - newTaipei.cityRate)).toBeLessThan(0.1)
  })

  it('占比最高的屋齡組，也是住宅數量最多的一組', () => {
    for (const finding of [taipei, newTaipei]) {
      const mostStock = Math.max(...finding.rows.map((row) => row.stock_share))
      expect(finding.largestShare.stock_share).toBe(mostStock)
    }
  })

  it('占比差最多的屋齡組，低度使用占比高於住宅占比', () => {
    for (const { widestGap } of [taipei, newTaipei]) {
      expect(widestGap.estimated_share).toBeGreaterThan(widestGap.stock_share)
    }
  })
})

describe('兩區比較的說明', () => {
  const districts = joinDistricts(
    read<LatestRow[]>('latest.json'),
    read<DistrictCollection>('districts.geojson'),
  )

  it('說宅數較多是因為住宅總數較多時，住宅總數真的較多', () => {
    for (const a of districts) {
      for (const b of districts) {
        const text = describePair(a, b)
        if (!text.includes('因為')) continue
        const more = a.low_use_homes >= b.low_use_homes ? a : b
        const other = more === a ? b : a
        expect(more.housing_stock).toBeGreaterThan(other.housing_stock)
        expect(text).toContain(`因為${more.district}`)
      }
    }
  })
})

describe('separate', () => {
  it('太近的標籤會推開，夠遠的不動', () => {
    expect(separate([10, 14, 100], 18)).toEqual([3, 21, 100])
  })
})
