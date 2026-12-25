import { readFileSync } from 'node:fs'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Question } from './data'
import { factorSteps } from './factorSteps'
import { describeFactor, formatChange, formatQuarters } from './format'
import { addRound, drawRound, isNewBest, judge, loadRecord, saveRecord, scoreRound } from './game'

const questions = JSON.parse(
  readFileSync(new URL('../../../data/processed/guess/questions.json', import.meta.url), 'utf-8'),
) as Question[]
const [sample] = questions

/** 固定的亂數，測試結果才會一樣 */
function fixedRandom(seed: number) {
  let state = seed
  return () => {
    state = (state * 16807) % 2147483647
    return state / 2147483647
  }
}

describe('勝負', () => {
  const question = { ...sample, price: 100, model_price: 110 }

  it('誤差小的人贏，猜高猜低一樣看待', () => {
    expect(judge(question, 95).winner).toBe('player')
    expect(judge(question, 80).winner).toBe('model')
    expect(judge(question, 90).winner).toBe('tie')
  })

  it('平手不算贏，平均誤差是各題誤差的平均', () => {
    const score = scoreRound([judge(question, 95), judge(question, 90), judge(question, 70)])
    expect(score.wins).toBe(1)
    expect(score.playerError).toBeCloseTo(0.15)
    expect(score.modelError).toBeCloseTo(0.1)
  })

  it('先比贏的題數，題數相同再比平均誤差', () => {
    const best = { wins: 2, error: 0.1 }
    expect(isNewBest({ wins: 3, playerError: 0.5, modelError: 0 }, best)).toBe(true)
    expect(isNewBest({ wins: 2, playerError: 0.09, modelError: 0 }, best)).toBe(true)
    expect(isNewBest({ wins: 2, playerError: 0.11, modelError: 0 }, best)).toBe(false)
    expect(isNewBest({ wins: 0, playerError: 0.9, modelError: 0 }, null)).toBe(true)
  })
})

describe('抽一輪的題目', () => {
  it('五題分屬不同的行政區', () => {
    for (let seed = 1; seed <= 50; seed++) {
      const round = drawRound(questions, [], 5, fixedRandom(seed))
      expect(new Set(round.map((question) => question.district)).size).toBe(5)
    }
  })

  it('沒玩過的題目優先', () => {
    const fresh = questions.filter((question) => question.id > 295).map((question) => question.id)
    const seen = questions.filter((question) => question.id <= 295).map((question) => question.id)
    const freshDistricts = new Set(questions.filter((q) => q.id > 295).map((q) => q.district))
    const round = drawRound(questions, seen, 5, fixedRandom(7))
    expect(round).toHaveLength(5)
    expect(round.filter((question) => fresh.includes(question.id))).toHaveLength(freshDistricts.size)
  })

  it('全部玩過之後重新開始，最佳紀錄保留', () => {
    const results = questions.slice(0, 5).map((question) => judge(question, question.price))
    const seen = questions.slice(5).map((question) => question.id)
    const record = addRound({ best: null, seen }, results, questions.length)
    expect(record.seen).toEqual([])
    expect(record.best?.wins).toBe(5)
  })
})

describe('瀏覽器的紀錄', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('存進去再讀出來一樣', () => {
    const store = new Map<string, string>()
    vi.stubGlobal('localStorage', {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => store.set(key, value),
    })
    expect(loadRecord()).toEqual({ best: null, seen: [] })
    saveRecord({ best: { wins: 3, error: 0.08 }, seen: [1, 2] })
    expect(loadRecord()).toEqual({ best: { wins: 3, error: 0.08 }, seen: [1, 2] })
  })

  it('儲存空間不能用或內容壞掉時，從頭開始', () => {
    const broken = () => {
      throw new Error('denied')
    }
    vi.stubGlobal('localStorage', { getItem: broken, setItem: broken })
    expect(loadRecord()).toEqual({ best: null, seen: [] })
    expect(() => saveRecord({ best: null, seen: [] })).not.toThrow()
    vi.stubGlobal('localStorage', { getItem: () => '{"seen":"x"}' })
    expect(loadRecord()).toEqual({ best: null, seen: [] })
  })
})

describe('模型拆解', () => {
  it('每一題從起點乘完，都等於模型的預測', () => {
    for (const question of questions) {
      const steps = factorSteps(question)
      expect(steps[0].from).toBe(question.base_price)
      expect(Math.abs(steps.at(-1)!.to / question.model_price - 1)).toBeLessThan(0.005)
    }
  })

  it('每個項目剛好出現一次，合併列在最後', () => {
    for (const question of questions) {
      const steps = factorSteps(question)
      const names = steps.flatMap((step) => (step.name ? [step.name] : step.merged))
      expect(names.toSorted()).toEqual(Object.keys(question.factors).toSorted())
      expect(steps.slice(0, -1).every((step) => step.name !== null)).toBe(true)
    }
  })
})

describe('文字格式', () => {
  it('倍數寫成增減百分比', () => {
    expect(formatChange(1.084)).toBe('+8.4%')
    expect(formatChange(0.9)).toBe('−10.0%')
    expect(formatChange(1.0002)).toBe('0.0%')
  })

  it('同一年的季別不重複寫年份', () => {
    expect(formatQuarters(['113Q1', '113Q4'])).toBe('113 年第 1 季到第 4 季')
    expect(formatQuarters(['114Q3', '115Q1'])).toBe('114 年第 3 季到 115 年第 1 季')
  })

  it('沒有資料的線索不會寫成 null', () => {
    const blank = { ...sample, total_floors: null, age: 0, mrt_distance: 0, rooms: 0, living_rooms: 0, bathrooms: 0 }
    expect(describeFactor('floor', blank)).toBe(`${sample.floor} 樓`)
    expect(describeFactor('age', blank)).toBe('未滿 1 年')
    expect(describeFactor('mrt', blank)).toContain('不到 50 公尺')
    expect(describeFactor('layout', blank)).toContain('可能沒有填')
  })
})
