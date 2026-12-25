import { useState, type FormEvent } from 'react'

type Props = {
  range: { min: number; max: number }
  hint: string
  onSubmit: (guess: number) => void
}

export function GuessForm({ range, hint, onSubmit }: Props) {
  // 空字串代表還沒猜，這時不能送出
  const [text, setText] = useState('')
  const [showHint, setShowHint] = useState(false)
  const guess = Number(text)
  const valid = text !== '' && Number.isFinite(guess) && guess > 0

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (valid) onSubmit(guess)
  }

  return (
    <form className="guess-form" onSubmit={submit}>
      <label className="guess-number">
        <span>你猜每坪</span>
        <input
          type="number"
          inputMode="decimal"
          min="1"
          max="999"
          step="any"
          value={text}
          placeholder="？"
          onChange={(event) => setText(event.target.value)}
        />
        <span>萬元</span>
      </label>
      <input
        type="range"
        aria-label="用拉桿選擇每坪單價（萬元）"
        min={range.min}
        max={range.max}
        step="1"
        value={valid ? guess : (range.min + range.max) / 2}
        data-untouched={!valid || undefined}
        onChange={(event) => setText(event.target.value)}
        // 剛好想猜一開始停的位置時，拉桿的值沒有變，不會觸發 onChange
        onClick={(event) => setText(event.currentTarget.value)}
      />
      <div className="range-ends" aria-hidden="true">
        <span>{range.min} 萬</span>
        <span>{range.max} 萬</span>
      </div>
      <div className="form-actions">
        <button type="submit" className="button" disabled={!valid}>
          就猜這個價格
        </button>
        {!showHint && (
          <button type="button" className="text-button" onClick={() => setShowHint(true)}>
            看提示
          </button>
        )}
      </div>
      <p className="form-hint" role="status">
        {showHint && hint}
      </p>
    </form>
  )
}
