import { lazy, Suspense, useEffect, useState } from 'react'
import Home from './Home'

const VacancyPage = lazy(() => import('./vacancy/VacancyPage'))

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
  const route = useRoute()
  const vacancy = route === '#/vacancy'

  useEffect(() => {
    document.title = vacancy ? '空屋之城｜雙北房市互動網站' : '雙北房市互動網站'
  }, [vacancy])

  if (!vacancy) return <Home />
  return (
    <Suspense fallback={<p className="page">載入中…</p>}>
      <VacancyPage />
    </Suspense>
  )
}
