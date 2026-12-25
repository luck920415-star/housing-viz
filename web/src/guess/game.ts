import type { Question } from './data'

export type Winner = 'player' | 'model' | 'tie'

export type Result = {
  question: Question
  guess: number
  playerError: number
  modelError: number
  winner: Winner
}

export type RoundScore = { wins: number; playerError: number; modelError: number }

/** best 是贏最多題的一輪，題數相同時取平均誤差較小的 */
export type GameRecord = { best: { wins: number; error: number } | null; seen: number[] }

const STORAGE_KEY = 'housing-viz:guess'
const EMPTY_RECORD: GameRecord = { best: null, seen: [] }

/** 有正負號的誤差，正值代表猜得比實際高 */
export function signedError(guess: number, price: number): number {
  return (guess - price) / price
}

export function judge(question: Question, guess: number): Result {
  const playerError = Math.abs(signedError(guess, question.price))
  const modelError = Math.abs(signedError(question.model_price, question.price))
  const winner = playerError === modelError ? 'tie' : playerError < modelError ? 'player' : 'model'
  return { question, guess, playerError, modelError, winner }
}

function mean(values: number[]): number {
  return values.reduce((sum, value) => sum + value, 0) / values.length
}

export function scoreRound(results: Result[]): RoundScore {
  return {
    wins: results.filter((result) => result.winner === 'player').length,
    playerError: mean(results.map((result) => result.playerError)),
    modelError: mean(results.map((result) => result.modelError)),
  }
}

function shuffle<T>(items: T[], random: () => number): T[] {
  const copy = [...items]
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1))
    ;[copy[i], copy[j]] = [copy[j], copy[i]]
  }
  return copy
}

/** 抽一輪的題目：沒玩過的優先，同一輪的行政區不重複 */
export function drawRound(
  questions: Question[],
  seen: number[],
  size: number,
  random: () => number = Math.random,
): Question[] {
  const seenIds = new Set(seen)
  const shuffled = shuffle(questions, random)
  const ordered = [
    ...shuffled.filter((question) => !seenIds.has(question.id)),
    ...shuffled.filter((question) => seenIds.has(question.id)),
  ]
  const districts = new Set<string>()
  return ordered
    .filter((question) => {
      if (districts.has(question.district)) return false
      districts.add(question.district)
      return true
    })
    .slice(0, size)
}

export function isNewBest(score: RoundScore, best: GameRecord['best']): boolean {
  if (!best || score.wins !== best.wins) return !best || score.wins > best.wins
  return score.playerError < best.error
}

/** 玩完一輪後的紀錄。全部題目都玩過就重新開始計算 */
export function addRound(record: GameRecord, results: Result[], questionCount: number): GameRecord {
  const score = scoreRound(results)
  const seen = [...new Set([...record.seen, ...results.map((result) => result.question.id)])]
  return {
    best: isNewBest(score, record.best) ? { wins: score.wins, error: score.playerError } : record.best,
    seen: seen.length >= questionCount ? [] : seen,
  }
}

// 無痕模式或停用儲存空間時會丟出例外，這時照常遊戲，只是不留紀錄
export function loadRecord(): GameRecord {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null') as Partial<GameRecord> | null
    if (!saved || !Array.isArray(saved.seen)) return EMPTY_RECORD
    const best = typeof saved.best?.wins === 'number' && typeof saved.best.error === 'number' ? saved.best : null
    return { best, seen: saved.seen.filter((id) => typeof id === 'number') }
  } catch {
    return EMPTY_RECORD
  }
}

export function saveRecord(record: GameRecord): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(record))
  } catch {
    // 存不進去就算了
  }
}
