import { expect, test, type Page } from '@playwright/test'
import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'

async function capture(page: Page, file: string) {
  await page.evaluate(() => document.fonts.ready.then(() => undefined))
  await page.screenshot({
    path: '../docs/manuales/capturas/' + file + '.png',
    animations: 'disabled',
  })
}
test('GIS-01 · elegir padrón homónimo, revisar norma y volver al listado', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  await expect(page.getByText('Datos de prueba')).toBeVisible()
  await capture(page, 'mapa-1440')
  const q = page.getByRole('searchbox')
  await q.fill('1234')
  await q.press('Enter')
  await expect(page.getByText('2 resultados')).toBeVisible()
  await expect(page.getByText('Padrón 1234 · José Pedro Varela')).toBeVisible()
  await page.getByText('Padrón 1234 · Minas').click()
  await expect(page.getByText('Requiere revisión técnica')).toBeVisible()
  await page.waitForLoadState('networkidle')
  await expect
    .poll(async () => Number(await page.locator('.map').getAttribute('data-features')))
    .toBeGreaterThan(1)
  await capture(page, 'ficha')
  await expect(page).toHaveURL(/\?padron=\d+$/)
  await page.goBack()
  await expect(page.getByText('2 resultados')).toBeVisible()
  await page.goForward()
  await expect(page.getByRole('heading', { name: 'Padrón 1234' })).toBeVisible()
  await page.getByText('Volver a la búsqueda').click()
  await expect(q).toHaveValue('1234')
})
test('GIS-03 · cancelar respuestas obsoletas al cambiar de ventana y zoom', async ({ page }) => {
  const urls: string[] = []
  let late = 0
  await page.route('**/capas/padrones/elementos?*', async (route) => {
    urls.push(route.request().url())
    if (urls.length === 1) {
      await new Promise((resolve) => setTimeout(resolve, 1100))
      late++
    }
    await route.continue().catch(() => {})
  })
  await page.goto('/')
  await expect.poll(() => urls.length).toBe(1)
  await page.getByTitle('Acercar').click()
  await expect.poll(() => urls.length).toBeGreaterThan(1)
  await page.getByTitle('Alejar').click()
  await page.getByTitle('Alejar').click()
  await expect.poll(() => late).toBe(1)
  const map = page.locator('.map')
  await expect(map).toHaveAttribute('data-features', '26')
  await page.getByTitle('Vista inicial').click()
  await expect(map).toHaveAttribute('data-features', '314')
  await page.getByRole('switch', { name: 'Padrones', exact: true }).click()
  await expect(map).toHaveAttribute('data-features', '26')
  expect(new Set(urls).size).toBeGreaterThan(1)
})
test('UI-01 · celular y teclado con callejero fuera de servicio', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/', { waitUntil: 'networkidle' })
  await capture(page, 'mapa-390')
  await page.route('**/minas.json', (r) => r.abort())
  await page.reload()
  await expect(page.getByText(/Callejero no disponible/)).toBeVisible()
  await page.getByRole('button', { name: 'Por dirección' }).press('Enter')
  const input = page.getByRole('searchbox')
  await input.focus()
  await page.keyboard.type('Treinta y Tres 500')
  await page.keyboard.press('Enter')
  await expect(page.getByText('Padrón 1234 · Minas')).toBeVisible()
  await page.getByRole('button', { name: /Padrón 1234 · Minas/ }).press('Enter')
  await expect(page.getByRole('heading', { name: 'Padrón 1234' })).toBeVisible()
  await page.getByRole('button', { name: 'Expandir panel' }).click()
  await expect(page.getByText('Requiere revisión técnica')).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 390)
  await capture(page, 'movil-sin-base')
})
test('LIC-01 · reconocimiento, avisos y licencia del callejero accesibles', async ({
  page,
  request,
}) => {
  await page.goto('/')
  const header = page.getByRole('banner')
  const visor = header.getByRole('button', { name: /Visor Urbano Lavalleja/i })
  const credito = header.getByRole('button', { name: 'Bloomberg Philanthropies' })
  for (const width of [1440, 831, 390, 320]) {
    await page.setViewportSize({ width, height: 844 })
    await expect(visor).toBeInViewport({ ratio: 1 })
    await expect(credito).toBeInViewport({ ratio: 1 })
    await expect(header).toHaveJSProperty('scrollWidth', width)
    await expect
      .poll(() =>
        header
          .locator('img')
          .evaluateAll(
            (imgs) =>
              imgs.filter((img) => img instanceof HTMLImageElement && img.naturalWidth > 0).length,
          ),
      )
      .toBe(2)
  }
  await credito.press('Enter')
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByRole('link', { name: 'Visor Urbano' })).toHaveAttribute(
    'href',
    'https://visorurbano.guadalajara.gob.mx/inicio',
  )
  await expect(dialog.getByRole('link', { name: 'Bloomberg Philanthropies' })).toHaveAttribute(
    'href',
    'https://www.bloomberg.org/',
  )
  await page.keyboard.press('Escape')
  await expect(credito).toBeFocused()
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.getByRole('button', { name: 'Acerca de y créditos' }).click()
  await expect(page.getByRole('dialog')).toContainText('Gobierno de Guadalajara')
  await expect(page.getByRole('dialog')).toContainText('No implica financiamiento')
  const r = await request.get('/avisos.txt')
  expect(await r.text()).toContain('leaflet@1.9.4')
  await expect(page.getByText('ODbL')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).not.toBeVisible()
})
test('PDF-01 · archivo informativo, verificación pública y hash', async ({ page, request }) => {
  const r = await request.get('/api/v1/padrones?q=1234&localidad=Minas')
  const d = (await r.json()).items[0]
  await page.goto('/?padron=' + d.id)
  const file = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Descargar ficha PDF' }).click()
  const pdf = await readFile(await (await file).path())
  expect(pdf.toString('ascii', 0, 4)).toEqual('%PDF')
  const sha = createHash('sha256').update(pdf).digest('hex')
  const duplicate = await request.get('/api/v1/padrones/' + d.id + '/ficha.pdf')
  expect(
    createHash('sha256')
      .update(await duplicate.body())
      .digest('hex'),
  ).toEqual(sha)
  await page.getByRole('button', { name: /Verificar/ }).click()
  await page.getByLabel('Código de verificación').fill('F-inexistente')
  await page.getByRole('dialog').getByRole('button', { name: 'Verificar' }).click()
  await expect(page.getByRole('alert')).toContainText('No encontramos')
})

test('MAP-02 · puntero, selección, volver y enlace de ventana', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  const map = page.locator('.atlas')
  const box = (await map.boundingBox())!
  const prev = await page.locator('.map-credits span').innerText()
  await map.hover({ position: { x: 300, y: 260 } })
  await expect(page.locator('.map-credits span')).not.toHaveText(prev)
  const search = await page.request.get('/api/v1/padrones?q=1234&localidad=Minas')
  const p = (await search.json()).items[0]
  await page.goto('/?padron=' + p.id, { waitUntil: 'networkidle' })
  await expect(page.getByText('Volver a la búsqueda')).toBeVisible()
  await page.getByText('Volver a la búsqueda').click()
  await expect(page.getByRole('searchbox')).toBeVisible()
  await map.click({ position: { x: box.width / 2, y: box.height / 2 } })
  await expect(page.getByRole('heading', { name: 'Padrón 1234' })).toBeVisible()
  await page.getByText('Volver a la búsqueda').click()
  await page.getByTitle('Compartir', { exact: true }).click()
  const url = await page.getByLabel('Enlace', { exact: true }).inputValue()
  expect(url).toContain('?mapa=')
  await page.goto(url, { waitUntil: 'networkidle' })
  await expect(page.locator('.map')).toHaveAttribute('data-features', /^[1-9]\d*$/)
})
test('MAP-03 · fuente, opacidad, leyenda y descarga por extensión e ID', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  await page.locator('.layer-main button').filter({ hasText: 'Padrones' }).click()
  await expect(page.locator('.layer-details')).toContainText('sintéticos')
  await expect(page.locator('.layer-details')).toContainText('Padrones · v')
  await page.getByRole('slider').press('ArrowLeft')
  await expect(page.getByRole('slider')).toHaveValue('0.6')
  await page.getByTitle('Compartir', { exact: true }).click()
  const saved = page.waitForEvent('download')
  await page.getByText('Descargar padrones visibles').click()
  const geo = JSON.parse(await readFile(await (await saved).path(), 'utf8'))
  expect(geo.features).toHaveLength(288)
  expect(Object.keys(geo.features[0].properties).sort()).toEqual(['id', 'nombre'])
  await page.goto('/?padron=' + geo.features[0].id)
  const selected = page.waitForEvent('download')
  await page.getByText('Descargar geometría GeoJSON').click()
  const shape = JSON.parse(await readFile(await (await selected).path(), 'utf8'))
  expect(shape.type).toBe('MultiPolygon')
})
test('MAP-04 · medir longitud, superficie, descargar polígono y limpiar', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  await page.getByTitle('Medir distancia').click()
  const map = page.locator('.atlas')
  await map.click({ position: { x: 220, y: 280 } })
  await map.click({ position: { x: 340, y: 280 } })
  await expect(page.locator('output')).toContainText(' m')
  await page.getByLabel('Tipo de medición').selectOption('area')
  await map.click({ position: { x: 300, y: 380 } })
  await expect(page.locator('output')).toContainText(' m²')
  const saved = page.waitForEvent('download')
  await page.getByTitle('Descargar dibujo GeoJSON').click()
  const geo = JSON.parse(await readFile(await (await saved).path(), 'utf8'))
  expect(geo.coordinates[0][0]).toEqual(geo.coordinates[0][3])
  await page.getByTitle('Borrar medición').click()
  await expect(page.locator('output')).toContainText('Marcá tres puntos')
  await page.getByTitle('Finalizar medición').click()
  await expect(page.locator('output')).not.toBeVisible()
})
test('MAP-05 · localidad y callejero local, limpiar y volver a buscar', async ({ page }) => {
  const request = page.waitForResponse('**/minas.json')
  await page.goto('/')
  expect((await request).ok()).toBeTruthy()
  await expect(page.getByText('© OpenStreetMap')).toBeVisible()
  await expect(page.locator('.base-canvas').first()).toBeVisible()
  await page.getByRole('combobox', { name: 'Localidad', exact: true }).selectOption('Minas')
  await page.getByRole('searchbox').fill('1234')
  await page.getByRole('searchbox').press('Enter')
  await expect(page.getByText('1 resultado', { exact: true })).toBeVisible()
  await expect(page.getByText('Padrón 1234 · Minas')).toBeVisible()
  await page.getByLabel('Limpiar resultados').click()
  await expect(page.getByRole('searchbox')).toHaveValue('')
  await expect(page.getByRole('combobox', { name: 'Localidad', exact: true })).toHaveValue('')
  await page.getByRole('searchbox').fill('1234')
  await page.getByRole('searchbox').press('Enter')
  await expect(page.getByText('2 resultados')).toBeVisible()
})
test('CAT-01 · consultar requisitos sin sesión y abrir registro y recuperación', async ({
  page,
}) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Trámites', exact: true }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByText('Permiso de construcción', { exact: true }).click()
  await expect(dialog.getByText('Plano de ensayo')).toBeVisible()
  const downloaded = page.waitForEvent('download')
  await dialog.getByRole('link', { name: 'Descargar requisitos' }).click()
  expect((await downloaded).suggestedFilename()).toMatch(/^requisitos-\d+-v1\.pdf$/)
  await dialog.getByText('Ingresar a mis trámites').click()
  await dialog.getByText('Crear cuenta').click()
  await expect(dialog.getByLabel('Nombre completo')).toBeVisible()
  await dialog.getByText('Volver al ingreso').click()
  await dialog.getByText('Recuperar contraseña').click()
  await expect(dialog.getByLabel(/código de recuperación/)).toBeVisible()
})
