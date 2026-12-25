import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { AgeAnalysis } from './AgeAnalysis'
import { Clues } from './Clues'
import { loadGuessData, type GuessData } from './data'
import { Factors } from './Factors'
import { formatError, formatPrice, formatQuarters, placeOf } from './format'
import { addRound, drawRound, isNewBest, judge, loadRecord, saveRecord, scoreRound, type Result } from './game'
import { GuessForm } from './GuessForm'
import { Notes } from './Notes'
import { Reveal } from './Reveal'
import { Summary } from './Summary'
import '../module.css'
import './guess.css'

// 地圖套件比較大，需要時才下載
const GuessMap = lazy(() => import('./GuessMap'))

export default function GuessPage() {
  const [data, setData] = useState<GuessData | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadGuessData().then(setData, (reason: Error) => setError(reason.message))
  }, [])

  if (error) return <p className="page">資料讀取失敗，請重新整理。（{error}）</p>
  if (!data) return <p className="page">讀取資料中…</p>
  return <GuessContent data={data} />
}

/** 畫面捲過頭、看不到這個元素的開頭時，捲回去 */
function reveal(element: HTMLElement | null) {
  if (element && element.getBoundingClientRect().top < 0) element.scrollIntoView()
}

function GuessContent({ data }: { data: GuessData }) {
  const { meta, questions } = data
  const [record, setRecord] = useState(loadRecord)
  const [round, setRound] = useState(() => drawRound(questions, record.seen, meta.round_size))
  const [results, setResults] = useState<Result[]>([])
  const [index, setIndex] = useState(0)
  const [newBest, setNewBest] = useState(false)
  const headingRef = useRef<HTMLHeadingElement>(null)
  const stageRef = useRef<HTMLDivElement>(null)
  const moved = useRef(false)

  const finished = index >= round.length
  const question = round[Math.min(index, round.length - 1)]
  const result = results[index]

  // 拉桿的範圍取整到十位數，涵蓋整個題庫
  const range = useMemo(() => {
    const prices = questions.map((q) => q.price)
    return {
      min: Math.floor(Math.min(...prices) / 10) * 10,
      max: Math.ceil(Math.max(...prices) / 10) * 10,
    }
  }, [questions])

  // 換題或揭曉後把焦點移到標題，鍵盤與報讀軟體才知道畫面變了
  useEffect(() => {
    if (!moved.current) return
    headingRef.current?.focus({ preventScroll: true })
    reveal(headingRef.current)
  }, [index, results.length])

  // 換題時地圖也換了，手機上要捲回地圖
  useEffect(() => {
    if (moved.current) reveal(stageRef.current)
  }, [index])

  const submit = (guess: number) => {
    moved.current = true
    setResults([...results, judge(question, guess)])
  }
  const next = () => {
    if (index === round.length - 1) {
      const updated = addRound(record, results, questions.length)
      setNewBest(isNewBest(scoreRound(results), record.best))
      setRecord(updated)
      saveRecord(updated)
    }
    setIndex(index + 1)
  }
  const restart = () => {
    setRound(drawRound(questions, record.seen, meta.round_size))
    setResults([])
    setIndex(0)
  }

  return (
    <div className="module guess">
      <header className="intro">
        <p className="back">
          <a href="#/">雙北房市互動網站</a>
        </p>
        <h1>房價猜猜看</h1>
        <p className="lead">
          {`這些是臺北市 ${formatQuarters(meta.periods.test)}的真實成交。看線索猜每坪單價，和機器學習模型比誰更接近，一輪 ${meta.round_size} 題。`}
        </p>
        {record.best && (
          <p className="best">
            {`你的最佳紀錄：一輪贏 ${record.best.wins} 題，平均誤差 ${formatError(record.best.error)}`}
          </p>
        )}
      </header>

      <div ref={stageRef} className="stage">
        {finished ? (
          <Summary results={results} newBest={newBest} headingRef={headingRef} onRestart={restart} />
        ) : (
          <section className="play">
            <Suspense fallback={<div className="map map-loading">載入地圖中…</div>}>
              <GuessMap question={question} cellMeters={meta.cell_meters} boundaries={data.boundaries} />
            </Suspense>
            <div className="card question">
              <Progress total={round.length} index={index} results={results} />
              <h2 ref={headingRef} tabIndex={-1}>
                {placeOf(question)}
              </h2>
              {result ? (
                <>
                  <Reveal result={result} last={index === round.length - 1} onNext={next} />
                  <Clues question={question} />
                </>
              ) : (
                <>
                  <Clues question={question} />
                  <GuessForm
                    key={question.id}
                    range={range}
                    hint={`${formatQuarters(meta.hint_quarters)}，${question.district}${question.home_type}的單價中位數是 ${formatPrice(question.hint_price)}。`}
                    onSubmit={submit}
                  />
                </>
              )}
            </div>
          </section>
        )}
        {!finished && result && <Factors question={question} meta={meta} />}
      </div>

      <AgeAnalysis rows={data.age} districts={data.ageDistrict} period={data.completeQuarters} />
      <Notes meta={meta} />
    </div>
  )
}

const WINNER_TEXT = { player: '你贏', model: '模型贏', tie: '平手' }

function Progress({ total, index, results }: { total: number; index: number; results: Result[] }) {
  return (
    <div className="progress">
      <span>{`第 ${index + 1} 題，共 ${total} 題`}</span>
      <ol aria-label="每題結果">
        {Array.from({ length: total }, (_, i) => {
          const winner = results[i]?.winner
          return (
            <li key={i} data-winner={winner} data-current={i === index || undefined}>
              <span className="visually-hidden">{`第 ${i + 1} 題 ${winner ? WINNER_TEXT[winner] : '還沒作答'}`}</span>
              <span aria-hidden="true">{winner === 'player' ? '✓' : winner === 'model' ? '✕' : winner ? '＝' : ''}</span>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
