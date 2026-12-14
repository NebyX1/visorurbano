import { expect, test } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
function fixture(action: string) {
  execFileSync('docker', ['compose', 'exec', '-T', 'backend', 'python', '-', action], {
    cwd: '..',
    input: readFileSync('../backend/tests/activar_xyz.py'),
    windowsHide: true,
  })
}
test('MAP-06 · activar fondo XYZ local, recibir teselas y ocultarlo', async ({ page, request }) => {
  const r = await request.get('/api/v1/ready')
  expect((await r.json()).ensayo).toEqual(true)
  fixture('activar')
  try {
    await page.goto('/', { waitUntil: 'networkidle' })
    const toggle = page.getByRole('switch', { name: 'Cobertura de prueba XYZ' })
    const result = page.waitForResponse((r) => r.url().includes('/orto-e2e-xyz/xyz/') && r.ok())
    await toggle.click()
    expect((await result).headers()['content-type']).toContain('image/png')
    await expect.poll(() => page.locator('.leaflet-tile-loaded').count()).toBeGreaterThan(0)
    await toggle.click()
    await expect(page.locator('.leaflet-tile-loaded')).toHaveCount(0)
  } finally {
    fixture('ocultar')
  }
})
