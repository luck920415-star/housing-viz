// 把 data/processed 複製到 web/public/data，dev 與 build 之前自動執行。
// data/processed 是網站數字的唯一來源，web/public/data 不進 git，也不要手動修改。
import { cp, mkdir, readdir, rm, stat } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const MAX_BYTES = 2 * 1024 * 1024

const webDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const sourceDir = path.resolve(webDir, '..', 'data', 'processed')
const targetDir = path.join(webDir, 'public', 'data')

await rm(targetDir, { recursive: true, force: true })
await mkdir(targetDir, { recursive: true })
await cp(sourceDir, targetDir, {
  recursive: true,
  filter: (file) => path.basename(file) !== '.gitkeep',
})

let fileCount = 0
for (const entry of await readdir(targetDir, { recursive: true })) {
  const info = await stat(path.join(targetDir, entry))
  if (!info.isFile()) continue
  fileCount += 1
  if (info.size > MAX_BYTES) {
    console.warn(`[copy-data] ${entry} 超過 2 MB，請先彙整或拆檔`)
  }
}
console.log(`[copy-data] 已複製 ${fileCount} 個檔案到 public/data`)
