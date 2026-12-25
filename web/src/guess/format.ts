import type { FactorName, Question } from './data'

export function formatPrice(price: number): string {
  return `${price.toFixed(1)} 萬`
}

export function formatError(error: number): string {
  return `${(error * 100).toFixed(1)}%`
}

/** 倍數寫成增減百分比，1.08 變成 +8.0% */
export function formatChange(multiplier: number): string {
  const percent = (multiplier - 1) * 100
  if (Math.abs(percent) < 0.05) return '0.0%'
  return `${percent > 0 ? '+' : '−'}${Math.abs(percent).toFixed(1)}%`
}

export function formatQuarter(quarter: string): string {
  const [year, number] = quarter.split('Q')
  return `${year} 年第 ${number} 季`
}

export function formatQuarters([first, last]: [string, string]): string {
  const [firstYear] = first.split('Q')
  const [lastYear, lastNumber] = last.split('Q')
  if (firstYear === lastYear) return `${formatQuarter(first)}到第 ${lastNumber} 季`
  return `${formatQuarter(first)}到 ${formatQuarter(last)}`
}

export function formatMonth(month: string): string {
  const [year, number] = month.split('-')
  return `${year} 年 ${Number(number)} 月`
}

export function placeOf(question: Question): string {
  return `${question.district}${question.road}`
}

/** 這一題在各項目的內容，線索與模型拆解共用 */
export function describeFactor(name: FactorName, q: Question): string {
  switch (name) {
    case 'location':
      return `${q.district}，地圖上的方格`
    case 'mrt':
      return `${q.mrt_station.replace(/站$/, '')}站，${q.mrt_distance === 0 ? '不到 50' : `約 ${q.mrt_distance.toLocaleString()}`} 公尺`
    case 'home_type':
      return `${q.home_type}，${q.has_elevator ? '有' : '沒有'}電梯`
    case 'age':
      return q.age === 0 ? '未滿 1 年' : `${q.age} 年`
    case 'floor':
      return q.total_floors === null ? `${q.floor} 樓` : `${q.floor} 樓，共 ${q.total_floors} 樓`
    case 'area':
      return `${q.area} 坪`
    case 'layout':
      // 資料沒有說明 0 房是開放格局還是沒有填
      if (q.rooms + q.living_rooms + q.bathrooms === 0) return '0 房 0 廳 0 衛，可能沒有填'
      return `${q.rooms} 房 ${q.living_rooms} 廳 ${q.bathrooms} 衛`
    case 'management':
      return q.has_management ? '有' : '沒有'
    case 'parking':
      return q.has_parking ? '有' : '沒有'
    case 'addition':
      return q.additions.length > 0 ? q.additions.join('、') : '備註沒有寫'
  }
}
