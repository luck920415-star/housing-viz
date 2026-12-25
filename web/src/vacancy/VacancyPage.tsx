import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { Analysis } from './Analysis'
import { CityView } from './CityView'
import { MARK, RATE_COLORS, rateLabels } from './colors'
import { COLORS } from './city/draw'
import { Compare, DistrictSelect, DistrictTable } from './Compare'
import { latestOf, loadVacancyData, NATION, type District, type Measure, type VacancyData } from './data'
import { formatHomes, formatPeriod, formatRate } from './format'
import { Notes } from './Notes'
import { Ranking } from './Ranking'
import { SingleBlock } from './SingleBlock'
import { TrendChart } from './TrendChart'
import { AgeChart, AreaChart } from './TypeCharts'
import '../module.css'
import './vacancy.css'

// 地圖套件比較大，需要時才下載
const DistrictMap = lazy(() => import('./DistrictMap'))

const PHONE_QUERY = '(max-width: 640px)'

function usePhone(): boolean {
  const [phone, setPhone] = useState(() => window.matchMedia(PHONE_QUERY).matches)
  useEffect(() => {
    const query = window.matchMedia(PHONE_QUERY)
    const update = () => setPhone(query.matches)
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])
  return phone
}

export default function VacancyPage() {
  const [data, setData] = useState<VacancyData | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadVacancyData().then(setData, (reason: Error) => setError(reason.message))
  }, [])

  if (error) return <p className="page">資料讀取失敗，請重新整理。（{error}）</p>
  if (!data) return <p className="page">讀取資料中…</p>
  return <VacancyContent data={data} />
}

function maxBy(districts: District[], value: (d: District) => number): District {
  return districts.reduce((best, d) => (value(d) > value(best) ? d : best))
}

function VacancyContent({ data }: { data: VacancyData }) {
  const { meta } = data
  const [cityFilter, setCityFilter] = useState<string | null>(null)
  const [measure, setMeasure] = useState<Measure>('rate')
  // 一開始放比率最高與宅數最多的兩區
  const [selected, setSelected] = useState<[string, string]>(() => [
    maxBy(data.districts, (d) => d.low_use_rate).id,
    maxBy(data.districts, (d) => d.low_use_homes).id,
  ])
  const nextSlot = useRef<0 | 1>(0)
  const compareRef = useRef<HTMLElement>(null)
  const phone = usePhone()

  const cities = useMemo(() => (cityFilter ? [cityFilter] : meta.cities), [cityFilter, meta.cities])
  const districts = useMemo(
    () => data.districts.filter((d) => cities.includes(d.city)),
    [data.districts, cities],
  )
  const nation = latestOf(data, NATION)
  const period = formatPeriod(meta.latest_period)

  const replace = (index: 0 | 1, id: string) => {
    setSelected((current) => (index === 0 ? [id, current[1]] : [current[0], id]))
  }
  const pick = (id: string) => {
    if (selected.includes(id)) return
    replace(nextSlot.current, id)
    nextSlot.current = nextSlot.current === 0 ? 1 : 0
  }
  const nameOf = (id: string) => data.districts.find((d) => d.id === id)!.district

  return (
    <div className="module vacancy">
      <header className="intro">
        <p className="back">
          <a href="#/">雙北房市互動網站</a>
        </p>
        <h1>空屋之城</h1>
        <p className="lead">
          {`${period}的雙北，一扇窗是 ${meta.homes_per_window} 宅。暗窗是低度使用（用電）住宅，平均每月用電在 ${meta.low_use_kwh} 度以下。用電少不等於空屋。`}
        </p>
        <dl className="totals">
          {meta.cities.map((city) => {
            const latest = latestOf(data, city)
            return (
              <div key={city}>
                <dt>{city}</dt>
                <dd>
                  <strong>{formatRate(latest.low_use_rate)}</strong>
                  <span>{formatHomes(latest.low_use_homes)}</span>
                </dd>
              </div>
            )
          })}
          <div>
            <dt>{NATION}</dt>
            <dd>
              <strong>{formatRate(nation.low_use_rate)}</strong>
              <span>{formatHomes(nation.low_use_homes)}</span>
            </dd>
          </div>
        </dl>
      </header>

      <div className="toolbar">
        <div className="segmented" role="group" aria-label="選擇範圍">
          <button type="button" aria-pressed={cityFilter === null} onClick={() => setCityFilter(null)}>
            雙北
          </button>
          {meta.cities.map((city) => (
            <button key={city} type="button" aria-pressed={cityFilter === city} onClick={() => setCityFilter(city)}>
              {city}
            </button>
          ))}
        </div>
        <div className="segmented" role="group" aria-label="選擇數字">
          <button type="button" aria-pressed={measure === 'rate'} onClick={() => setMeasure('rate')}>
            比率
          </button>
          <button type="button" aria-pressed={measure === 'homes'} onClick={() => setMeasure('homes')}>
            宅數
          </button>
        </div>
        <button
          type="button"
          className="jump"
          onClick={() => compareRef.current?.scrollIntoView({ behavior: 'smooth' })}
        >
          比較 {nameOf(selected[0])}、{nameOf(selected[1])}
        </button>
      </div>

      <section>
        <p className="legend">
          <span>
            <span className="swatch window" style={{ background: COLORS.lit }} />
            其他住宅
          </span>
          <span>
            <span className="swatch window" style={{ background: COLORS.dark }} />
            低度使用住宅
          </span>
          <span>
            {!phone && '街區由北到南、由西到東排列。'}窗戶位置是示意，不代表哪一棟真的低度使用。
          </span>
        </p>
        {phone ? (
          <PhoneCity data={data} districts={districts} cities={cities} />
        ) : (
          <CityView districts={districts} measure={measure} selected={selected} onSelect={pick} />
        )}
      </section>

      <section ref={compareRef} className="anchor">
        <h2>兩區並排</h2>
        <p className="hint">
          {`點${phone ? '' : '街區、'}地圖或排行會換掉其中一區，也可以直接用選單。兩邊的窗戶一樣大，街區大小可以直接比。`}
        </p>
        <Compare data={data} selected={selected} onChange={replace} />
      </section>

      <section>
        <h2>{districts.length} 區的{measure === 'rate' ? '低度使用比率' : '低度使用宅數'}</h2>
        <div className="map-and-ranking">
          <div>
            <MapLegend measure={measure} />
            <Suspense fallback={<div className="map map-loading">載入地圖中…</div>}>
              <DistrictMap
                districts={districts}
                boundaries={data.boundaries}
                measure={measure}
                selected={selected}
                onSelect={pick}
              />
            </Suspense>
          </div>
          <Ranking
            districts={districts}
            measure={measure}
            nationRate={nation.low_use_rate}
            selected={selected}
            onSelect={pick}
          />
        </div>
      </section>

      <section>
        <h2>不同屋齡的低度使用住宅</h2>
        <p className="hint">官方只公布全市的比率，宅數與占全市的比例是估算值。</p>
        {measure === 'rate' && <TickLegend />}
        <AgeChart data={data} cities={cities} measure={measure} />
      </section>

      <section>
        <h2>不同面積的低度使用住宅</h2>
        <p className="hint">面積別只有比率，沒有宅數，看不出哪一組的低度使用住宅最多。</p>
        <TickLegend />
        <AreaChart data={data} cities={cities} />
      </section>

      <section>
        <h2>歷年變化</h2>
        <p className="hint">上半年與下半年的用電季節不同，所以分開看。</p>
        <TrendChart data={data} />
      </section>

      <Analysis data={data} />
      <Notes data={data} />
    </div>
  )
}

function TickLegend() {
  return (
    <p className="legend">
      <span>
        <span className="tick" />
        全國同組的比率
      </span>
    </p>
  )
}

function MapLegend({ measure }: { measure: Measure }) {
  if (measure === 'homes') {
    return (
      <p className="legend">
        <span>
          <span className="swatch round" style={{ background: MARK }} />
          圓圈面積和低度使用宅數成正比
        </span>
      </p>
    )
  }
  return (
    <p className="legend">
      {rateLabels().map((label, i) => (
        <span key={label}>
          <span className="swatch" style={{ background: RATE_COLORS[i] }} />
          {label}
        </span>
      ))}
    </p>
  )
}

/** 手機畫面放不下整座城市，先選一區再看街區 */
function PhoneCity({
  data,
  districts,
  cities,
}: {
  data: VacancyData
  districts: District[]
  cities: string[]
}) {
  const [picked, setPicked] = useState(districts[0].id)
  const district = districts.find((d) => d.id === picked) ?? districts[0]
  const options = useMemo(
    () => ({ ...data, districts, meta: { ...data.meta, cities } }),
    [data, districts, cities],
  )
  return (
    <div className="card">
      <DistrictSelect label="選擇行政區" data={options} value={district.id} onChange={setPicked} />
      <SingleBlock district={district} />
      <DistrictTable district={district} />
    </div>
  )
}
