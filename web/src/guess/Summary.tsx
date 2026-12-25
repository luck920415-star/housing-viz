import type { RefObject } from 'react'
import { formatError, formatPrice, placeOf } from './format'
import { scoreRound, type Result } from './game'

type Props = {
  results: Result[]
  newBest: boolean
  headingRef: RefObject<HTMLHeadingElement | null>
  onRestart: () => void
}

const WINNER_TEXT = { player: '你', model: '模型', tie: '平手' }

export function Summary({ results, newBest, headingRef, onRestart }: Props) {
  const score = scoreRound(results)
  return (
    <section className="summary">
      <h2 ref={headingRef} tabIndex={-1}>
        {`${results.length} 題裡，你贏了 ${score.wins} 題`}
      </h2>
      <dl className="scores">
        <div>
          <dt>你的平均誤差</dt>
          <dd>{formatError(score.playerError)}</dd>
        </div>
        <div>
          <dt>模型的平均誤差</dt>
          <dd>{formatError(score.modelError)}</dd>
        </div>
      </dl>
      {newBest && <p className="new-best">這是你目前最好的一輪。</p>}
      <div className="table-scroll">
        <table className="round-table">
          <thead>
            <tr>
              <th scope="col">題目</th>
              <th scope="col" className="number">
                實際
              </th>
              <th scope="col" className="number">
                你猜
              </th>
              <th scope="col" className="number">
                模型猜
              </th>
              <th scope="col">比較準</th>
            </tr>
          </thead>
          <tbody>
            {results.map((result) => (
              <tr key={result.question.id}>
                <th scope="row">
                  {placeOf(result.question)}
                  <small>{`${result.question.home_type}，${result.question.area} 坪`}</small>
                </th>
                <td className="number">{formatPrice(result.question.price)}</td>
                <td className="number">
                  {formatPrice(result.guess)}
                  <small>{`差 ${formatError(result.playerError)}`}</small>
                </td>
                <td className="number">
                  {formatPrice(result.question.model_price)}
                  <small>{`差 ${formatError(result.modelError)}`}</small>
                </td>
                <td>{WINNER_TEXT[result.winner]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <button type="button" className="button" onClick={onRestart}>
        再玩一輪
      </button>
    </section>
  )
}
