import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { joinDistricts, type DistrictCollection, type LatestRow } from '../data'
import { buildBlock } from './buildings'
import { layoutBlocks, splitRows } from './layout'

const read = <T,>(name: string): T =>
  JSON.parse(readFileSync(new URL(`../../../../data/processed/vacancy/${name}`, import.meta.url), 'utf-8'))
const districts = joinDistricts(
  read<LatestRow[]>('latest.json'),
  read<DistrictCollection>('districts.geojson'),
)

describe('buildBlock', () => {
  it('每一區畫出來的窗戶數與暗窗數和資料相同，位置不重複', () => {
    for (const district of districts) {
      const block = buildBlock(district.id, district.windows_total, district.windows_dark)
      expect(block.windows).toHaveLength(district.windows_total)
      expect(block.windows.filter((window) => window.dark)).toHaveLength(district.windows_dark)
      const cells = new Set(block.windows.map((window) => `${window.column},${window.row}`))
      expect(cells.size).toBe(district.windows_total)
      for (const { column, row } of block.windows) {
        expect(column).toBeLessThan(block.columns)
        expect(row).toBeLessThan(block.rows)
      }
    }
  })

  it('同一區每次排出一樣的畫面', () => {
    expect(buildBlock('甲', 300, 20)).toEqual(buildBlock('甲', 300, 20))
  })
})

describe('layoutBlocks', () => {
  it('同一排由西到東，下一排都比上一排南邊', () => {
    const items = districts.map((district) => ({ ...district, width: 80, height: 100 }))
    const rows = splitRows(items, 1000)
    expect(rows.length).toBeGreaterThan(1)
    for (const [i, row] of rows.slice(1).entries()) {
      expect(Math.max(...row.map((d) => d.lat))).toBeLessThanOrEqual(Math.min(...rows[i].map((d) => d.lat)))
    }
    const { items: placed } = layoutBlocks(items, 1000)
    for (const [i, box] of placed.slice(1).entries()) {
      if (box.y !== placed[i].y) continue
      const lon = (id: string) => districts.find((d) => d.id === id)!.lon
      expect(lon(box.id)).toBeGreaterThanOrEqual(lon(placed[i].id))
    }
  })

  for (const width of [700, 960, 1160]) {
    it(`寬度 ${width} 時街區不重疊、不超出畫面`, () => {
      const items = districts.map((district) => {
        const block = buildBlock(district.id, district.windows_total, district.windows_dark)
        return { ...district, width: Math.max(64, block.columns * 4), height: block.rows * 5 + 40 }
      })
      const layout = layoutBlocks(items, width)
      for (const [i, a] of layout.items.entries()) {
        expect(a.x).toBeGreaterThanOrEqual(-0.01)
        expect(a.x + a.width).toBeLessThanOrEqual(width + 0.01)
        for (const b of layout.items.slice(i + 1)) {
          const apart =
            a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y
          expect(apart, `${a.id} 和 ${b.id} 重疊`).toBe(true)
        }
      }
    })
  }
})
