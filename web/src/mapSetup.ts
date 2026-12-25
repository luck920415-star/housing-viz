import 'maplibre-gl/dist/maplibre-gl.css'
import { setWorkerUrl, type MapOptions } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'

setWorkerUrl(workerUrl)

export function supportsWebGL(): boolean {
  return document.createElement('canvas').getContext('webgl2') !== null
}

/** 兩張地圖共用的操作方式 */
export const MAP_BEHAVIOR = {
  dragRotate: false,
  pitchWithRotate: false,
  touchPitch: false,
  // 捲動頁面時不要被地圖攔截
  cooperativeGestures: true,
  locale: {
    'CooperativeGesturesHandler.WindowsHelpText': '按住 Ctrl 再滾動可以縮放地圖',
    'CooperativeGesturesHandler.MacHelpText': '按住 ⌘ 再滾動可以縮放地圖',
    'CooperativeGesturesHandler.MobileHelpText': '用兩指移動地圖',
    'NavigationControl.ZoomIn': '放大',
    'NavigationControl.ZoomOut': '縮小',
  },
} satisfies Partial<MapOptions>
