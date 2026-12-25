import { loadJson } from '../loadJson'
import type { Source } from '../Sources'
import type { DistrictCollection } from '../vacancy/data'

export type FactorName =
  | 'location'
  | 'mrt'
  | 'home_type'
  | 'age'
  | 'floor'
  | 'area'
  | 'layout'
  | 'management'
  | 'parking'
  | 'addition'

export type Question = {
  id: number
  district: string
  road: string
  /** 方格中心，不是門牌的位置 */
  lon: number
  lat: number
  mrt_station: string
  mrt_distance: number
  home_type: string
  age: number
  floor: number
  total_floors: number | null
  area: number
  rooms: number
  living_rooms: number
  bathrooms: number
  has_elevator: boolean
  has_management: boolean
  has_parking: boolean
  additions: string[]
  /** 民國年月，例如 114-07 */
  sale_month: string
  price: number
  model_price: number
  hint_price: number
  base_price: number
  /** 每一項讓模型的預測乘上幾倍 */
  factors: Record<FactorName, number>
}

export type Meta = {
  question_count: number
  per_district: number
  round_size: number
  cell_meters: number
  distance_step: number
  periods: Record<'train' | 'valid' | 'test', [string, string]>
  hint_quarters: [string, string]
  level_quarters: [string, string]
  opponent_test: { sales: number; median_ape: number; within_10_percent: number }
  factor_labels: Record<FactorName, string>
  sample_steps: { step: string; after: number }[]
  sources: Source[]
}

export type AgeRow = {
  home_type: string
  group_order: number
  group_name: string
  sale_count: number
  median_price: number | null
  median_ratio: number | null
}

export type AgeDistrictRow = {
  district: string
  younger_count: number
  older_count: number
  younger_price: number | null
  older_price: number | null
  gap_percent: number | null
}

export type GuessData = {
  meta: Meta
  questions: Question[]
  boundaries: DistrictCollection
  age: AgeRow[]
  ageDistrict: AgeDistrictRow[]
  completeQuarters: [string, string]
}

const CITY = '臺北市'

export async function loadGuessData(): Promise<GuessData> {
  const [meta, questions, boundaries, age, ageDistrict, lvr] = await Promise.all([
    loadJson<Meta>('guess/meta.json'),
    loadJson<Question[]>('guess/questions.json'),
    loadJson<DistrictCollection>('vacancy/districts.geojson'),
    loadJson<AgeRow[]>('lvr/age_relative.json'),
    loadJson<AgeDistrictRow[]>('lvr/age_district.json'),
    loadJson<{ complete_quarters: [string, string] }>('lvr/meta.json'),
  ])
  const features = boundaries.features.filter((feature) => feature.properties.city === CITY)
  return {
    meta,
    questions,
    boundaries: { ...boundaries, features },
    age,
    ageDistrict,
    completeQuarters: lvr.complete_quarters,
  }
}
