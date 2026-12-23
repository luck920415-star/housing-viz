import 'maplibre-gl/dist/maplibre-gl.css'
import { LngLatBounds, Map as MapLibreMap, NavigationControl, setWorkerUrl } from 'maplibre-gl'
import type { ExpressionSpecification } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import { useEffect, useMemo, useRef, useState } from 'react'
import { DistrictFacts } from './CityView'
import { MARK, NEUTRAL_AREA, RATE_BREAKS, RATE_COLORS, SURFACE } from './colors'
import { districtId, type District, type DistrictCollection, type Measure } from './data'

setWorkerUrl(workerUrl)

const MAX_RADIUS = 20
const SELECTED_LAYERS = [
  ['selected-casing', '#0a0f1f', 7],
  ['selected', '#ffffff', 2.5],
] as const

type Props = {
  districts: District[]
  boundaries: DistrictCollection
  measure: Measure
  selected: string[]
  onSelect: (id: string) => void
}

type Hover = { id: string; x: number; y: number; mapWidth: number }

function supportsWebGL(): boolean {
  return document.createElement('canvas').getContext('webgl2') !== null
}

const rateFill: ExpressionSpecification = [
  'step',
  ['get', 'low_use_rate'],
  RATE_COLORS[0],
  ...RATE_BREAKS.flatMap((limit, i) => [limit, RATE_COLORS[i + 1]]),
] as unknown as ExpressionSpecification

export default function DistrictMap({ districts, boundaries, measure, selected, onSelect }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<MapLibreMap | null>(null)
  const onSelectRef = useRef(onSelect)
  const [ready, setReady] = useState(false)
  const [supported] = useState(supportsWebGL)
  const [hover, setHover] = useState<Hover | null>(null)

  useEffect(() => {
    onSelectRef.current = onSelect
  }, [onSelect])

  // 只畫目前篩選到的縣市
  const sources = useMemo(() => {
    const byId = new Map(districts.map((d) => [d.id, d]))
    const maxHomes = Math.max(...districts.map((d) => d.low_use_homes))
    const areas = boundaries.features.flatMap((feature) => {
      const id = districtId(feature.properties.city, feature.properties.district)
      const district = byId.get(id)
      if (!district) return []
      return [{ ...feature, properties: { id, low_use_rate: district.low_use_rate } }]
    })
    const circles = districts.map((d) => ({
      type: 'Feature' as const,
      geometry: { type: 'Point' as const, coordinates: [d.lon, d.lat] },
      // 面積和宅數成正比，所以半徑用平方根
      properties: { id: d.id, radius: MAX_RADIUS * Math.sqrt(d.low_use_homes / maxHomes) },
    }))
    return {
      areas: { type: 'FeatureCollection' as const, features: areas },
      circles: { type: 'FeatureCollection' as const, features: circles },
    }
  }, [districts, boundaries])

  const bounds = useMemo(() => {
    const box = new LngLatBounds()
    for (const feature of sources.areas.features) {
      const { geometry } = feature
      const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates
      for (const polygon of polygons) {
        for (const point of polygon[0]) box.extend(point as [number, number])
      }
    }
    return box
  }, [sources])

  useEffect(() => {
    if (!containerRef.current) return
    const map = new MapLibreMap({
        container: containerRef.current,
        style: {
          version: 8,
          sources: {},
          layers: [{ id: 'background', type: 'background', paint: { 'background-color': SURFACE } }],
        },
        center: [121.6, 25],
        zoom: 8.5,
        minZoom: 7.5,
        maxZoom: 13,
        dragRotate: false,
        pitchWithRotate: false,
        touchPitch: false,
        attributionControl: false,
        // 捲動頁面時不要被地圖攔截
        cooperativeGestures: true,
        locale: {
          'CooperativeGesturesHandler.WindowsHelpText': '按住 Ctrl 再滾動可以縮放地圖',
          'CooperativeGesturesHandler.MacHelpText': '按住 ⌘ 再滾動可以縮放地圖',
          'CooperativeGesturesHandler.MobileHelpText': '用兩指移動地圖',
          'NavigationControl.ZoomIn': '放大',
          'NavigationControl.ZoomOut': '縮小',
        },
      })
    mapRef.current = map
    map.touchZoomRotate.disableRotation()
    map.addControl(new NavigationControl({ showCompass: false }), 'top-right')

    map.on('load', () => {
      const empty = { type: 'FeatureCollection' as const, features: [] }
      map.addSource('areas', { type: 'geojson', data: empty })
      map.addSource('circles', { type: 'geojson', data: empty })
      map.addLayer({ id: 'areas', type: 'fill', source: 'areas', paint: { 'fill-color': NEUTRAL_AREA } })
      map.addLayer({
        id: 'borders',
        type: 'line',
        source: 'areas',
        paint: { 'line-color': SURFACE, 'line-width': 1.5 },
      })
      map.addLayer({
        id: 'circles',
        type: 'circle',
        source: 'circles',
        // 小圓畫在大圓上面，才不會被蓋住
        layout: { 'circle-sort-key': ['-', ['get', 'radius']] },
        paint: {
          'circle-color': MARK,
          'circle-radius': ['get', 'radius'],
          'circle-stroke-color': SURFACE,
          'circle-stroke-width': 1.5,
        },
      })
      // 白線底下墊一層深色，淺色的區才看得出被選取
      for (const [id, color, width] of SELECTED_LAYERS) {
        map.addLayer({
          id,
          type: 'line',
          source: 'areas',
          paint: { 'line-color': color, 'line-width': width },
          filter: ['in', ['get', 'id'], ['literal', []]],
        })
      }
      setReady(true)
    })

    for (const layer of ['areas', 'circles']) {
      map.on('mousemove', layer, (event) => {
        const id = event.features?.[0]?.properties.id as string | undefined
        if (!id) return
        map.getCanvas().style.cursor = 'pointer'
        setHover({
          id,
          x: event.point.x,
          y: event.point.y,
          mapWidth: map.getContainer().clientWidth,
        })
      })
      map.on('mouseleave', layer, () => {
        map.getCanvas().style.cursor = ''
        setHover(null)
      })
    }
    map.on('click', (event) => {
      if (!map.getLayer('areas')) return
      const [feature] = map.queryRenderedFeatures(event.point, { layers: ['circles', 'areas'] })
      if (feature) onSelectRef.current(feature.properties.id as string)
    })

    return () => {
      map.remove()
      mapRef.current = null
      setReady(false)
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !ready) return
    map.getSource<import('maplibre-gl').GeoJSONSource>('areas')?.setData(sources.areas)
    map.getSource<import('maplibre-gl').GeoJSONSource>('circles')?.setData(sources.circles)
    map.fitBounds(bounds, { padding: 16, duration: 0 })
  }, [ready, sources, bounds])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !ready) return
    map.setPaintProperty('areas', 'fill-color', measure === 'rate' ? rateFill : NEUTRAL_AREA)
    map.setLayoutProperty('circles', 'visibility', measure === 'homes' ? 'visible' : 'none')
  }, [ready, measure])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !ready) return
    for (const [id] of SELECTED_LAYERS) {
      map.setFilter(id, ['in', ['get', 'id'], ['literal', selected]])
    }
  }, [ready, selected])

  const hovered = hover ? districts.find((d) => d.id === hover.id) : undefined

  if (!supported) {
    return <p className="map-failed">這個瀏覽器無法顯示地圖，可以改看排行，數字相同。</p>
  }
  return (
    <div className="map">
      <div ref={containerRef} className="map-canvas" />
      {hover && hovered && (
        <div
          className="tooltip"
          style={{ left: Math.min(Math.max(hover.x, 110), hover.mapWidth - 110), top: hover.y + 16 }}
        >
          <DistrictFacts district={hovered} />
        </div>
      )}
    </div>
  )
}
