import type { FactorName, Question } from './data'

/** 影響未滿 1% 的項目合併成一列 */
const SMALL = Math.log(1.01)

export type FactorStep = {
  /** 合併的那一列是 null */
  name: FactorName | null
  merged: FactorName[]
  multiplier: number
  from: number
  to: number
}

/** 從起點開始，依影響由大到小把每一項乘上去，最後一步的 to 就是模型的預測 */
export function factorSteps(question: Question): FactorStep[] {
  const factors = (Object.entries(question.factors) as [FactorName, number][])
    .map(([name, multiplier]) => ({ name, multiplier, size: Math.abs(Math.log(multiplier)) }))
    .sort((a, b) => b.size - a.size)
  const large = factors.filter((factor) => factor.size >= SMALL)
  const small = factors.filter((factor) => factor.size < SMALL)

  const steps: FactorStep[] = []
  let price = question.base_price
  const add = (name: FactorName | null, merged: FactorName[], multiplier: number) => {
    steps.push({ name, merged, multiplier, from: price, to: price * multiplier })
    price *= multiplier
  }
  for (const factor of large) add(factor.name, [], factor.multiplier)
  if (small.length === 1) add(small[0].name, [], small[0].multiplier)
  if (small.length > 1) {
    const names = small.map((factor) => factor.name)
    add(null, names, small.reduce((product, factor) => product * factor.multiplier, 1))
  }
  return steps
}
