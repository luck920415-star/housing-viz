import type { StyleSpecification } from 'maplibre-gl'
import { SURFACE } from '../vacancy/colors'

const STYLE_URL = 'https://tiles.openfreemap.org/styles/dark'
const TIMEOUT = 8000

/** 底圖原本接近全黑，改成和網站一致的夜藍色，道路與路名也比較看得清楚 */
const FILL_COLORS: Record<string, string> = {
  water: '#0b2148',
  landuse_residential: '#161e38',
  landcover_wood: '#17303a',
  landuse_park: '#17303a',
  building: '#1b2442',
  'aeroway-area': '#1c2544',
}
const LINE_COLORS: Record<string, string> = {
  waterway: '#0b2148',
  highway_path: '#222c50',
  highway_minor: '#2a3560',
  highway_major_casing: '#1a2240',
  highway_major_inner: '#3d4b7d',
  highway_major_subtle: '#3d4b7d',
  highway_motorway_casing: '#1a2240',
  highway_motorway_inner: '#4b5b92',
  highway_motorway_subtle: '#4b5b92',
  'aeroway-runway': '#2a3560',
  'aeroway-runway-casing': '#1a2240',
  'aeroway-taxiway': '#222c50',
}
const LABEL_COLOR = '#b4bdd6'
const LABEL_HALO = '#10162a'

function restyle(style: StyleSpecification): StyleSpecification {
  const layers = style.layers.map((layer) => {
    if (layer.type === 'background') return { ...layer, paint: { ...layer.paint, 'background-color': SURFACE } }
    if (layer.type === 'fill' && FILL_COLORS[layer.id]) {
      const color = FILL_COLORS[layer.id]
      return { ...layer, paint: { ...layer.paint, 'fill-color': color, 'fill-outline-color': color } }
    }
    if (layer.type === 'line' && LINE_COLORS[layer.id]) {
      return { ...layer, paint: { ...layer.paint, 'line-color': LINE_COLORS[layer.id] } }
    }
    if (layer.type === 'symbol' && JSON.stringify(layer.layout?.['text-field'] ?? '').includes('name:')) {
      return {
        ...layer,
        // 地名原本是中英並列，只留中文
        layout: { ...layer.layout, 'text-field': ['coalesce', ['get', 'name:nonlatin'], ['get', 'name']] },
        paint: { ...layer.paint, 'text-color': LABEL_COLOR, 'text-halo-color': LABEL_HALO },
      }
    }
    return layer
  })
  return { ...style, layers } as StyleSpecification
}

/** 底圖讀不到時用空白背景，題目照樣能玩 */
export async function loadBasemap(): Promise<{ style: StyleSpecification; failed: boolean }> {
  try {
    const response = await fetch(STYLE_URL, { signal: AbortSignal.timeout(TIMEOUT) })
    if (!response.ok) throw new Error(String(response.status))
    return { style: restyle((await response.json()) as StyleSpecification), failed: false }
  } catch {
    const background = { id: 'background', type: 'background', paint: { 'background-color': SURFACE } } as const
    return { style: { version: 8, sources: {}, layers: [background] }, failed: true }
  }
}
