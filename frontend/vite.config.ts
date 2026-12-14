import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
const env = loadEnv('development', process.cwd(), [
  'VITE_PROXY_TARGET',
  'ALLOWED_HOSTS',
  'CORS_ALLOWED_ORIGINS',
])
const target = env.VITE_PROXY_TARGET || 'http://127.0.0.1:8189'
export default defineConfig({
  appType: 'mpa',
  envPrefix: ['VITE_', 'PUBLIC_API_BASE_URL', 'PUBLIC_ALLOWED_URLS'],
  plugins: [
    react(),
    {
      name: 'rutas-publicas',
      configureServer(server) {
        server.middlewares.use((req, _res, next) => {
          if (req.url?.split('?')[0] === '/verificar')
            req.url = req.url.replace('/verificar', '/index.html')
          next()
        })
      },
    },
  ],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('/node_modules/leaflet/')) return 'leaflet'
          if (process.env.VITE_MARCAS_ORIGINALES === '1' && id.includes('/src/marcas/')) {
            return 'marcas'
          }
        },
      },
    },
  },
  server: {
    allowedHosts: (env.ALLOWED_HOSTS || '')
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean),
    cors: {
      origin: (env.CORS_ALLOWED_ORIGINS || 'http://127.0.0.1:5173,http://localhost:5173')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      credentials: true,
    },
    proxy: { '/api': target, '/admin': target, '/assets/': target },
  },
  test: { environment: 'jsdom', include: ['src/**/*.test.tsx'] },
})
