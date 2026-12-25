import type { FactorName, Question } from './data'
import { describeFactor, formatMonth } from './format'

const CLUES: [FactorName, string][] = [
  ['home_type', '型態'],
  ['age', '屋齡'],
  ['floor', '樓層'],
  ['area', '坪數'],
  ['layout', '格局'],
  ['mrt', '最近捷運'],
  ['management', '管理組織'],
  ['parking', '車位'],
  ['addition', '增建'],
]

export function Clues({ question }: { question: Question }) {
  return (
    <dl className="clues">
      <div>
        <dt>成交</dt>
        <dd>{formatMonth(question.sale_month)}</dd>
      </div>
      {CLUES.map(([name, label]) => (
        <div key={name}>
          <dt>{label}</dt>
          <dd>{describeFactor(name, question)}</dd>
        </div>
      ))}
    </dl>
  )
}
