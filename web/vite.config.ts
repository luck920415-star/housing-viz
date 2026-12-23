import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  // 用相對路徑，GitHub Pages 的子路徑與 Cloudflare Pages 的根路徑都能用
  base: './',
  plugins: [react()],
})
