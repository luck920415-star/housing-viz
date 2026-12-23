import { cityColor } from './colors'
import { NATION, type AgeRow, type AreaRow, type Measure, type VacancyData } from './data'
import { formatGroup, formatNumber, formatRate, formatShare } from './format'

type Props = { data: VacancyData; cities: string[]; measure: Measure }

type GroupRow = {
  key: number
  name: string
  value: number
  reference?: number
  columns: string[]
}

type GroupBarsProps = {
  title: string
  color: string
  headers: string[]
  rows: GroupRow[]
  max: number
}

/** 一個縣市的橫條圖。數字直接寫在旁邊，不需要另外的資料表 */
function GroupBars({ title, color, headers, rows, max }: GroupBarsProps) {
  return (
    <table className="group-bars">
      <caption>
        <span className="swatch" style={{ background: color }} />
        {title}
      </caption>
      <thead>
        <tr>
          <th scope="col">分組</th>
          <th scope="col" className="bar-cell">
            <span className="visually-hidden">長條圖</span>
          </th>
          {headers.map((header) => (
            <th scope="col" className="number" key={header}>
              {header}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.key}>
            <th scope="row">{formatGroup(row.name)}</th>
            <td className="bar-cell">
              <span className="track">
                <span className="bar" style={{ width: `${(row.value / max) * 100}%`, background: color }} />
                {row.reference !== undefined && (
                  <span
                    className="tick"
                    style={{ left: `${(row.reference / max) * 100}%` }}
                    title={`全國同組 ${formatRate(row.reference)}`}
                  />
                )}
              </span>
            </td>
            {row.columns.map((column, i) => (
              <td className="number" key={headers[i]}>
                {column}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function nationRates(rows: (AgeRow | AreaRow)[]): Map<number, number> {
  return new Map(
    rows.filter((row) => row.city === NATION).map((row) => [row.group_order, row.low_use_rate]),
  )
}

export function AgeChart({ data, cities, measure }: Props) {
  const nation = nationRates(data.age)
  const rows = data.age.filter((row) => cities.includes(row.city))
  const max =
    measure === 'rate'
      ? Math.max(...rows.map((row) => row.low_use_rate), ...nation.values())
      : Math.max(...rows.map((row) => row.estimated_homes))

  return (
    <div className="panels">
      {cities.map((city) => (
        <GroupBars
          key={city}
          title={city}
          color={cityColor(data.meta.cities, city)}
          headers={measure === 'rate' ? ['比率', '估算宅數'] : ['估算宅數', '占全市']}
          max={max}
          rows={rows
            .filter((row) => row.city === city)
            .map((row) => ({
              key: row.group_order,
              name: row.group_name,
              value: measure === 'rate' ? row.low_use_rate : row.estimated_homes,
              reference: measure === 'rate' ? nation.get(row.group_order) : undefined,
              columns:
                measure === 'rate'
                  ? [formatRate(row.low_use_rate), formatNumber(row.estimated_homes)]
                  : [formatNumber(row.estimated_homes), formatShare(row.estimated_share)],
            }))}
        />
      ))}
    </div>
  )
}

export function AreaChart({ data, cities }: Omit<Props, 'measure'>) {
  const nation = nationRates(data.area)
  const rows = data.area.filter((row) => cities.includes(row.city))
  const max = Math.max(...rows.map((row) => row.low_use_rate), ...nation.values())

  return (
    <div className="panels">
      {cities.map((city) => (
        <GroupBars
          key={city}
          title={city}
          color={cityColor(data.meta.cities, city)}
          headers={['比率']}
          max={max}
          rows={rows
            .filter((row) => row.city === city)
            .map((row) => ({
              key: row.group_order,
              name: row.group_name,
              value: row.low_use_rate,
              reference: nation.get(row.group_order),
              columns: [formatRate(row.low_use_rate)],
            }))}
        />
      ))}
    </div>
  )
}
