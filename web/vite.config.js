import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// La web reenvía /api al backend (ADR 0001). En Docker Compose, BACKEND_URL
// apunta al servicio backend; en local, al puerto 8000 de la máquina.
const backend = process.env.BACKEND_URL ?? 'http://localhost:8000'
const proxy = { '/api': { target: backend, changeOrigin: true } }

export default defineConfig({
  plugins: [react()],
  server: { host: true, port: 5173, strictPort: true, proxy },
  preview: { host: true, port: 5173, strictPort: true, proxy },
  test: { environment: 'jsdom' },
})
