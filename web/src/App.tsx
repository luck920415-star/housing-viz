import { lazy, Suspense, useEffect, useState, type ComponentType } from 'react'
import Home from './Home'

const PAGES: Record<string, { title: string; Page: ComponentType }> = {
  '#/vacancy': { title: '空屋之城', Page: lazy(() => import('./vacancy/VacancyPage')) },
  '#/guess': { title: '房價猜猜看', Page: lazy(() => import('./guess/GuessPage')) },
}

function useRoute(): string {
  const [route, setRoute] = useState(() => window.location.hash)
  useEffect(() => {
    const update = () => {
      setRoute(window.location.hash)
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  return route
}

export default function App() {
  const current = PAGES[useRoute()]

  useEffect(() => {
    document.title = current ? `${current.title}｜雙北房市互動網站` : '雙北房市互動網站'
  }, [current])

  if (!current) return <Home />
  return (
    <Suspense fallback={<p className="page">載入中…</p>}>
      <current.Page />
    </Suspense>
  )
}
