import { scaleLog } from 'd3-scale'
import { DOWN_COLOR, MODEL_COLOR, UP_COLOR } from './colors'
import type { Meta, Question } from './data'
import { factorSteps } from './factorSteps'
import { describeFactor, formatChange, formatPrice, formatQuarters } from './format'

export function Factors({ question, meta }: { question: Question; meta: Meta }) {
  const steps = factorSteps(question)
  const prices = [question.base_price, question.model_price, ...steps.map((step) => step.to)]
  // 倍數相乘，所以用對數刻度，同樣的百分比長度才會一樣
  const scale = scaleLog([Math.min(...prices) * 0.97, Math.max(...prices) * 1.03], [0, 100])

  return (
    <section className="factors">
      <h2>模型怎麼猜這一題</h2>
      <p className="hint">
        從模型的平均預測開始，每一項讓價格乘上一個倍數，依影響由大到小排列。這是模型計算的過程，不是房價的成因。
      </p>
      <p className="legend">
        <span>
          <span className="swatch" style={{ background: UP_COLOR }} />
          讓預測變高
        </span>
        <span>
          <span className="swatch" style={{ background: DOWN_COLOR }} />
          讓預測變低
        </span>
      </p>
      <table className="factor-table">
        <thead>
          <tr>
            <th scope="col">項目</th>
            <th scope="col" className="bar-cell">
              <span className="visually-hidden">累積到這一項的價格</span>
            </th>
            <th scope="col" className="number">
              增減
            </th>
          </tr>
        </thead>
        <tbody>
          <tr className="factor-end">
            <th scope="row">
              起點
              <small>{`模型的平均預測，${formatQuarters(meta.level_quarters)}的價格水準`}</small>
            </th>
            <td className="bar-cell">
              <span className="step-track">
                <span className="step-point" style={{ left: `${scale(question.base_price)}%` }} />
              </span>
            </td>
            <td className="number">{formatPrice(question.base_price)}</td>
          </tr>
          {steps.map((step) => {
            const left = scale(Math.min(step.from, step.to))
            const right = scale(Math.max(step.from, step.to))
            return (
              <tr key={step.name ?? 'others'}>
                <th scope="row">
                  {step.name ? meta.factor_labels[step.name] : `其他 ${step.merged.length} 項`}
                  <small>
                    {step.name
                      ? describeFactor(step.name, question)
                      : step.merged.map((name) => meta.factor_labels[name]).join('、')}
                  </small>
                </th>
                <td className="bar-cell">
                  <span className="step-track">
                    <span
                      className="step-bar"
                      style={{
                        left: `${left}%`,
                        width: `max(2px, ${right - left}%)`,
                        background: step.multiplier >= 1 ? UP_COLOR : DOWN_COLOR,
                      }}
                    />
                  </span>
                </td>
                <td className="number">{formatChange(step.multiplier)}</td>
              </tr>
            )
          })}
          <tr className="factor-end">
            <th scope="row">模型的預測</th>
            <td className="bar-cell">
              <span className="step-track">
                <span
                  className="step-point"
                  style={{ left: `${scale(question.model_price)}%`, background: MODEL_COLOR }}
                />
              </span>
            </td>
            <td className="number">{formatPrice(question.model_price)}</td>
          </tr>
        </tbody>
      </table>
    </section>
  )
}
