import { expect, test } from '@playwright/test'

test('Acceso · el proxy conserva los 404 y no expone el panel de gestión', async ({
  page,
  request,
}) => {
  for (const path of [
    '/admin',
    '/admin/',
    '/admin/2fa',
    '/admin/dashboard',
    '/admin/login/',
    '/admin/usuarios',
    '/admin/logout',
    '/__panel',
    '/index.html',
    '/ruta-inexistente',
    '/api/v1/usuarios',
    '/api/v1/admin/capas',
    '/api/v1/auditoria',
  ]) {
    const r = await request.get(path, { maxRedirects: 0 })
    expect(r.status(), path).toBe(404)
    expect(r.headers().location).toBeUndefined()
  }
  await page.goto('/admin/login')
  await expect(page.getByRole('heading', { name: 'Acceso de administración' })).toBeVisible()
  await expect(page.getByLabel('Correo electrónico')).toBeVisible()
  await expect(page.getByLabel(/Cuánto es/)).toBeVisible()
  await page.setViewportSize({ width: 320, height: 568 })
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 320)
  await page.screenshot({ path: '../docs/manuales/capturas/acceso-admin.png' })
})

test('Acceso · configuración pública y orígenes permitidos', async ({ request, baseURL }) => {
  const config = await (await request.get('/config.js')).text()
  expect(config).toContain('/api/v1')
  expect(config).not.toMatch(/password|SECRET_KEY|database|backend:8000/i)
  const mala = 'https://ejemplo.invalid'
  const cors = await request.fetch('/api/v1/sesion', {
    method: 'OPTIONS',
    headers: {
      Origin: baseURL!,
      'Access-Control-Request-Headers': 'Content-Type, X-CSRF-Token',
      'Access-Control-Request-Method': 'POST',
    },
  })
  expect(cors.status()).toBe(204)
  expect(cors.headers()['access-control-allow-origin']).toBe(baseURL)
  expect(cors.headers()['access-control-allow-credentials']).toBe('true')
  const denegada = await request.get('/api/v1/sesion', { headers: { Origin: mala } })
  expect(denegada.status()).toBe(403)
  expect(denegada.headers()['access-control-allow-origin']).toBeUndefined()
  const asset = await request.get('/marca.svg', { headers: { Origin: mala } })
  expect(asset.headers()['access-control-allow-origin']).toBeUndefined()
  const host = await request.get('/', { headers: { Host: 'ejemplo.invalid' } })
  expect(host.status()).toBe(404)
})
