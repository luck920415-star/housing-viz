import { scaleLinear } from 'd3-scale'
import { formatError, formatPrice } from './format'
import { signedError, type Result } from './game'
import { ACTUAL_COLOR, MODEL_COLOR, PLAYER_COLOR } from './colors'

const VERDICT = { player: '你比較準', model: '模型比較準', tie: '平手' }

function describeError(guess: number, price: number): string {
  const error = signedError(guess, price)
  if (Math.abs(error) < 0.0005) return '完全命中'
  return `${error > 0 ? '高' : '低'} ${formatError(Math.abs(error))}`
}

export function Reveal({ result, last, onNext }: { result: Result; last: boolean; onNext: () => void }) {
  const { question, guess, winner } = result
  const rows = [
    { name: '實際', price: question.price, note: '', color: ACTUAL_COLOR },
    { name: '你猜', price: guess, note: describeError(guess, question.price), color: PLAYER_COLOR },
    {
      name: '模型猜',
      price: question.model_price,
      note: describeError(question.model_price, question.price),
      color: MODEL_COLOR,
    },
  ]
  const prices = rows.map((row) => row.price)
  const low = Math.min(...prices)
  const high = Math.max(...prices)
  const room = Math.max((high - low) * 0.12, 2)
  const scale = scaleLinear([low - room, high + room], [0, 100])

  return (
    <div className="reveal">
      <p className="verdict" data-winner={winner} role="status">
        {VERDICT[winner]}
      </p>
      <p className="actual">
        實際成交每坪 <strong>{formatPrice(question.price)}</strong>
      </p>
      <table className="price-line">
        <caption className="visually-hidden">三個價格的比較</caption>
        <tbody>
          {rows.map((row) => (
            <tr key={row.name}>
              <th scope="row">{row.name}</th>
              <td className="dot-cell" aria-hidden="true">
                <span className="dot-track">
                  <span className="actual-line" style={{ left: `${scale(question.price)}%` }} />
                  <span
                    className="gap-line"
                    style={{
                      left: `${scale(Math.min(row.price, question.price))}%`,
                      width: `${Math.abs(scale(row.price) - scale(question.price))}%`,
                      background: row.color,
                    }}
                  />
                  <span className="dot" style={{ left: `${scale(row.price)}%`, background: row.color }} />
                </span>
              </td>
              <td className="number">{formatPrice(row.price)}</td>
              <td className="number error">{row.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <button type="button" className="button" onClick={onNext}>
        {last ? '看這一輪的結果' : '下一題'}
      </button>
    </div>
  )
}
