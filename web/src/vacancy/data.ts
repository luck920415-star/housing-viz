import type { Feature, FeatureCollection, MultiPolygon, Polygon } from 'geojson'

export type LatestRow = {
  city: string
  district: string
  period: string
  low_use_homes: number
  low_use_rate: number
  housing_stock: number
  city_share: number
  windows_total: number
  windows_dark: number
}

export type TrendRow = {
  city: string
  period: string
  year: number
  half: number
  low_use_homes: number
  low_use_rate: number
  rate_change: number | null
}

export type AgeRow = {
  city: string
  group_order: number
  group_name: string
  low_use_rate: number
  estimated_homes: number
  estimated_share: number
  stock_share: number
}

export type AreaRow = {
  city: string
  group_order: number
  group_name: string
  low_use_rate: number
}

export type Meta = {
  latest_period: string
  first_period: string
  homes_per_window: number
  low_use_kwh: number
  cities: string[]
  recomputed_periods: string[]
  sources: Source[]
}

export type Source = {
  name: string
  agency: string
  period: string
  license: string
  url: string
}

export type DistrictProperties = { city: string; district: string; lon: number; lat: number }
export type DistrictFeature = Feature<Polygon | MultiPolygon, DistrictProperties>
export type DistrictCollection = FeatureCollection<Polygon | MultiPolygon, DistrictProperties>

/** 一個行政區的統計與位置，畫面上的所有元件都用這個型別 */
export type District = LatestRow & { id: string; lon: number; lat: number }

export type VacancyData = {
  meta: Meta
  districts: District[]
  trend: TrendRow[]
  age: AgeRow[]
  area: AreaRow[]
  boundaries: DistrictCollection
}

export type Measure = 'rate' | 'homes'

/** 官方資料裡代表全國的列 */
export const NATION = '全國'

export function districtId(city: string, district: string): string {
  return `${city}${district}`
}

export function joinDistricts(rows: LatestRow[], boundaries: DistrictCollection): District[] {
  const points = new Map(
    boundaries.features.map(({ properties }) => [
      districtId(properties.city, properties.district),
      properties,
    ]),
  )
  return rows.map((row) => {
    const id = districtId(row.city, row.district)
    const point = points.get(id)
    if (!point) throw new Error(`${id} 沒有對應的行政區界線`)
    return { ...row, id, lon: point.lon, lat: point.lat }
  })
}

async function readJson<T>(name: string): Promise<T> {
  const response = await fetch(`${import.meta.env.BASE_URL}data/vacancy/${name}`)
  if (!response.ok) throw new Error(`讀不到 ${name}（${response.status}）`)
  return (await response.json()) as T
}

export async function loadVacancyData(): Promise<VacancyData> {
  const [meta, latest, trend, age, area, boundaries] = await Promise.all([
    readJson<Meta>('meta.json'),
    readJson<LatestRow[]>('latest.json'),
    readJson<TrendRow[]>('trend.json'),
    readJson<AgeRow[]>('age.json'),
    readJson<AreaRow[]>('area.json'),
    readJson<DistrictCollection>('districts.geojson'),
  ])
  return { meta, trend, age, area, boundaries, districts: joinDistricts(latest, boundaries) }
}

/** 最新一期某個縣市（或全國）的官方數字 */
export function latestOf(data: VacancyData, city: string): TrendRow {
  const row = data.trend.find((r) => r.city === city && r.period === data.meta.latest_period)
  if (!row) throw new Error(`${city} 沒有 ${data.meta.latest_period} 的資料`)
  return row
}
