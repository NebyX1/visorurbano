import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: 'e2e',
  workers: 1,
  timeout: 60000,
  use: {
    baseURL: 'http://127.0.0.1:' + (process.env.HTTP_PORT || '8189'),
    locale: 'es-UY',
    timezoneId: 'America/Montevideo',
    viewport: { width: 1440, height: 900 },
    browserName: 'chromium',
  },
  reporter: [['list'], ['junit', { outputFile: '../docs/pruebas/e2e.xml' }]],
})
