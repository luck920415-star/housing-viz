import { useMemo } from 'react'
import type { District, VacancyData } from './data'
import { describePair } from './describePair'
import { formatHomes, formatNumber, formatRate, formatShare } from './format'
import { SingleBlock } from './SingleBlock'

type Props = {
  data: VacancyData
  selected: [string, string]
  onChange: (index: 0 | 1, id: string) => void
}

export function Compare({ data, selected, onChange }: Props) {
  const pair = useMemo(
    () => selected.map((id) => data.districts.find((d) => d.id === id)!) as [District, District],
    [data.districts, selected],
  )

  return (
    <div className="compare">
      <div className="compare-cards">
        {pair.map((district, i) => (
          <article className="card" key={i === 0 ? 'left' : 'right'}>
            <DistrictSelect
              label={i === 0 ? '第一個行政區' : '第二個行政區'}
              data={data}
              value={district.id}
              onChange={(id) => onChange(i as 0 | 1, id)}
            />
            <SingleBlock district={district} sameScaleAs={pair} />
            <DistrictTable district={district} />
          </article>
        ))}
      </div>
      <p className="compare-summary" aria-live="polite">
        {describePair(pair[0], pair[1])}
      </p>
    </div>
  )
}

export function DistrictTable({ district }: { district: District }) {
  return (
    <dl className="facts">
      <div>
        <dt>低度使用比率</dt>
        <dd>{formatRate(district.low_use_rate)}</dd>
      </div>
      <div>
        <dt>低度使用宅數</dt>
        <dd>{formatHomes(district.low_use_homes)}</dd>
      </div>
      <div>
        <dt>住宅總數</dt>
        <dd>{formatHomes(district.housing_stock)}</dd>
      </div>
      <div>
        <dt>占{district.city}低度使用住宅</dt>
        <dd>{formatShare(district.city_share)}</dd>
      </div>
      <div>
        <dt>窗戶</dt>
        <dd>
          {formatNumber(district.windows_total)} 扇，暗 {formatNumber(district.windows_dark)} 扇
        </dd>
      </div>
    </dl>
  )
}

type SelectProps = {
  label: string
  data: VacancyData
  value: string
  onChange: (id: string) => void
}

export function DistrictSelect({ label, data, value, onChange }: SelectProps) {
  return (
    <label className="select">
      <span className="visually-hidden">{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {data.meta.cities.map((city) => (
          <optgroup key={city} label={city}>
            {data.districts
              .filter((district) => district.city === city)
              .map((district) => (
                <option key={district.id} value={district.id}>
                  {district.district}
                </option>
              ))}
          </optgroup>
        ))}
      </select>
    </label>
  )
}
