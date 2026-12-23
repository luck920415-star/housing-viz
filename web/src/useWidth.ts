import { useCallback, useState, type RefCallback } from 'react'

/** 量元素目前的寬度，視窗大小改變時更新 */
export function useWidth(): [RefCallback<HTMLElement>, number] {
  const [width, setWidth] = useState(0)

  const ref = useCallback((element: HTMLElement | null) => {
    if (!element) return
    // 一掛上畫面就先量一次，第一次顯示時版面才不會跳動
    setWidth(element.clientWidth)
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)))
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  return [ref, width]
}
