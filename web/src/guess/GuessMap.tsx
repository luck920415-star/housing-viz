import {
  AttributionControl,
  Map as MapLibreMap,
  NavigationControl,
  type GeoJSONSource,
} from 'maplibre-gl'
import { useEffect, useRef, useState } from 'react'
import { MAP_BEHAVIOR, supportsWebGL } from '../mapSetup'
import type { DistrictCollection } from '../vacancy/data'
import { loadBasemap } from './basemap'
import type { Question } from './data'

const START_ZOOM = 14.2
const METERS_PER_DEGREE = 111_320
const HIGHLIGHT = '#ffd27a'

type Props = { question: Question; cellMeters: number; boundaries: DistrictCollection }

function cellPolygon({ lon, lat }: Question, meters: number) {
  const height = meters / 2 / METERS_PER_DEGREE
  const width = height / Math.cos((lat * Math.PI) / 180)
  const ring = [
    [lon - width, lat - height],
    [lon + width, lat - height],
    [lon + width, lat + height],
    [lon - width, lat + height],
    [lon - width, lat - height],
  ]
  return {
    type: 'Feature' as const,
    properties: {},
    geometry: { type: 'Polygon' as const, coordinates: [ring] },
  }
}

export default function GuessMap({ question, cellMeters, boundaries }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<MapLibreMap | null>(null)
  const startRef = useRef(question)
  const [ready, setReady] = useState(false)
  const [tilesFailed, setTilesFailed] = useState(false)
  const [supported] = useState(supportsWebGL)

  useEffect(() => {
    const container = containerRef.current
    if (!container) return
    let cancelled = false

    void loadBasemap().then(({ style, failed }) => {
      if (cancelled) return
      setTilesFailed(failed)
      const { lon, lat } = startRef.current
      const map = new MapLibreMap({
        container,
        style,
        center: [lon, lat],
        zoom: START_ZOOM,
        minZoom: 9,
        // 再放大就看得到單棟建物的輪廓，題目只需要大約位置
        maxZoom: 16,
        attributionControl: false,
        ...MAP_BEHAVIOR,
      })
      mapRef.current = map
      map.touchZoomRotate.disableRotation()
      map.addControl(new NavigationControl({ showCompass: false }), 'top-right')
      map.addControl(new AttributionControl({ compact: false }), 'bottom-right')
      // 不等圖磚載完，樣式一好就先畫方格
      map.once('style.load', () => {
        map.addSource('districts', { type: 'geojson', data: boundaries })
        map.addSource('cell', { type: 'geojson', data: cellPolygon(startRef.current, cellMeters) })
        map.addLayer({
          id: 'districts',
          type: 'line',
          source: 'districts',
          paint: { 'line-color': '#b4bdd6', 'line-width': 1.5, 'line-dasharray': [3, 2], 'line-opacity': 0.7 },
        })
        map.addLayer({
          id: 'cell-fill',
          type: 'fill',
          source: 'cell',
          paint: { 'fill-color': HIGHLIGHT, 'fill-opacity': 0.25 },
        })
        map.addLayer({
          id: 'cell-line',
          type: 'line',
          source: 'cell',
          paint: { 'line-color': HIGHLIGHT, 'line-width': 2.5 },
        })
        setReady(true)
      })
    })

    return () => {
      cancelled = true
      mapRef.current?.remove()
      mapRef.current = null
      setReady(false)
    }
  }, [boundaries, cellMeters])

  useEffect(() => {
    startRef.current = question
    const map = mapRef.current
    if (!map || !ready) return
    map.getSource<GeoJSONSource>('cell')?.setData(cellPolygon(question, cellMeters))
    // 使用者設定減少動態效果時，MapLibre 會直接跳過去
    map.flyTo({ center: [question.lon, question.lat], zoom: START_ZOOM, duration: 1200 })
  }, [question, cellMeters, ready])

  if (!supported) {
    return <p className="map-failed">這個瀏覽器無法顯示地圖，可以改看旁邊的行政區與路段。</p>
  }
  return (
    <div className="map">
      <div
        ref={containerRef}
        className="map-canvas"
        role="region"
        aria-label={`地圖，方格在${question.district}${question.road}附近`}
      />
      {tilesFailed && <p className="tiles-failed">底圖讀取失敗，只顯示行政區界與方格。</p>}
    </div>
  )
}
