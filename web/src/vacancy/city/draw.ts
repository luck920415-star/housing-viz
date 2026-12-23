import type { Block } from './buildings'

/** 一扇窗佔的格子大小（CSS 像素），窗與窗之間留 1 像素 */
export type Cell = { width: number; height: number }

export const COLORS = {
  building: '#1c2547',
  lit: '#ffd27a',
  dark: '#46548a',
  street: '#333f66',
}

/** 大樓外牆比窗戶多出來的寬度 */
const WALL = 1

export function blockSize(block: Block, cell: Cell): { width: number; height: number } {
  return { width: block.columns * cell.width + WALL * 2, height: block.rows * cell.height + WALL * 2 }
}

/** 把一個街區畫在 (x, y)，y 是街區頂端，大樓從底部往上長 */
export function drawBlock(
  context: CanvasRenderingContext2D,
  block: Block,
  cell: Cell,
  x: number,
  y: number,
): void {
  const ground = y + blockSize(block, cell).height

  context.fillStyle = COLORS.building
  for (const tower of block.towers) {
    const height = tower.rows * cell.height + WALL * 2
    context.fillRect(
      x + tower.column * cell.width,
      ground - height,
      tower.columns * cell.width + WALL,
      height,
    )
  }

  for (const dark of [false, true]) {
    context.fillStyle = dark ? COLORS.dark : COLORS.lit
    for (const window of block.windows) {
      if (window.dark !== dark) continue
      context.fillRect(
        x + WALL + window.column * cell.width,
        ground - WALL - (window.row + 1) * cell.height + 1,
        cell.width - 1,
        cell.height - 1,
      )
    }
  }
}

/** 依螢幕解析度設定畫布大小，回傳已縮放好的繪圖環境 */
export function prepareCanvas(
  canvas: HTMLCanvasElement,
  width: number,
  height: number,
): CanvasRenderingContext2D | null {
  const ratio = window.devicePixelRatio || 1
  canvas.width = Math.round(width * ratio)
  canvas.height = Math.round(height * ratio)
  canvas.style.width = `${width}px`
  canvas.style.height = `${height}px`
  const context = canvas.getContext('2d')
  if (!context) return null
  context.setTransform(ratio, 0, 0, ratio, 0, 0)
  context.clearRect(0, 0, width, height)
  return context
}
