import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // the browser calls /api/chat on :5173, Vite forwards it to FastAPI on :8000
      '/api': 'http://localhost:8000',
    },
  },
})
