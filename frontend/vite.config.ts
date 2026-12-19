import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const backendPort = process.env.BACKEND_PORT ?? '8000'
const frontendPort = Number(process.env.FRONTEND_PORT ?? '5173')

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Runs on this computer only, so a big single bundle is fine.
  build: { chunkSizeWarningLimit: 2000 },
  server: {
    port: frontendPort,
    strictPort: true,
    // Calls to /api/* go to the FastAPI backend.
    proxy: {
      '/api': `http://127.0.0.1:${backendPort}`,
    },
  },
})
