import { expect, test, type Page } from '@playwright/test'
import { readFile } from 'node:fs/promises'

async function captura(page: Page, nombre: string) {
  await page.waitForLoadState('networkidle')
  await page.evaluate(() => document.fonts.ready.then(() => undefined))
  await page.screenshot({
    path: '../docs/manuales/capturas/' + nombre + '.png',
    animations: 'disabled',
  })
}

test('Minas · foto, capas reales, geositios y aislamiento del ensayo', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: /Ver Minas con datos reales/ }).click()
  await expect(page.getByText(/5\.?497 padrones/)).toBeVisible()
  await expect(page.getByText('Minas · IDE', { exact: true })).toHaveCount(0)
  const imagen = page.locator('.vuelo-minas img.leaflet-tile-loaded').first()
  await expect(imagen).toHaveJSProperty('naturalWidth', 640)
  const orden = await page.locator('.leaflet-tile-pane').evaluate((pane) => {
    const nivel = (tipo: string) => Number(getComputedStyle(pane.querySelector(tipo)!).zIndex)
    return nivel('.vuelo-minas') > nivel('canvas')
  })
  expect(orden).toBe(true)
  await expect(page.locator('.map')).toHaveAttribute('data-features', /^[1-9]\d+$/)
  await expect(page.locator('.punto-minas')).toHaveCount(10)
  await captura(page, 'minas-ide')
  const foto = page.getByRole('switch', { name: /Foto aérea/ })
  await foto.click()
  await expect(imagen).toHaveCount(0)
  await page.getByRole('button', { name: 'Mapa base' }).click()
  await page.getByRole('button', { name: 'Foto aérea', exact: true }).click()
  await expect(foto).toBeChecked()
  await page.getByRole('switch', { name: 'Categorías de suelo' }).click()
  await page.getByTitle('Plaza Libertad').click()
  await expect(page.getByRole('status')).toContainText('sin padrón asociado')
  await page.getByTitle('Cerrar aviso').click()
  await page.getByTitle('Casa de la Cultura').click()
  await expect(page.getByRole('heading', { name: 'Padrón 5342' })).toBeVisible()
  await expect(page.locator('.ficha')).toContainText('Urbano')
  await expect(page.locator('.ficha')).toContainText('Lavalleja 572')
  await expect(page.getByRole('button', { name: 'Iniciar trámite' })).toBeVisible()
  await expect(page.locator('.ficha')).toContainText('Trámite de prueba sin validez oficial')
  await expect(page.locator('.ficha')).toContainText('Sin normativa validada')
  await page.getByTitle('Compartir', { exact: true }).click()
  await expect(page.getByLabel('Enlace', { exact: true })).toHaveValue(/datos=ide&numero=5342/)
  await page.getByRole('button', { name: 'Cerrar enlace' }).click()
  await page.getByRole('link', { name: 'Ver padrones de prueba' }).click()
  await expect(page.getByText('Datos de prueba')).toBeVisible()
})

test('Minas · enlaces por número y dirección, descarga y clic en el terreno', async ({ page }) => {
  await page.goto('/?datos=ide')
  for (const n of [4063, 5053, 5342]) {
    await page
      .locator('.atajos-minas')
      .getByRole('button', { name: new RegExp('Padrón ' + n) })
      .click()
    await expect(page).toHaveURL(new RegExp('datos=ide&numero=' + n))
    await expect(page.getByRole('heading', { name: 'Padrón ' + n })).toBeVisible()
    await expect(page.locator('.ficha')).toContainText('Categoría de sueloUrbano')
    if (n === 4063) {
      await page.reload()
      await expect(page.getByRole('heading', { name: 'Padrón 4063' })).toBeVisible()
      await expect(page.locator('.ficha')).toContainText('Teatro Lavalleja')
      await captura(page, 'minas-teatro')
      const download = page.waitForEvent('download')
      await page.getByRole('link', { name: /Descargar geometría/ }).click()
      expect((await download).suggestedFilename()).toBe('minas-4063.geojson')
    }
    await page.getByRole('button', { name: 'Volver a la búsqueda' }).click()
  }
  const input = page.getByRole('searchbox')
  await input.fill('Lavalleja 572')
  await input.press('Enter')
  await page.getByRole('button', { name: /Padrón 5342 · Minas/ }).click()
  await expect(page.locator('.ficha')).toContainText('Casa de la Cultura')
  await page.goto('/?datos=ide&mapa=-34.37427264,-55.23762902,19', { waitUntil: 'networkidle' })
  await page.getByRole('switch', { name: 'Geositios' }).click()
  await page.locator('.atlas').click()
  await expect(page.locator('.ficha')).toContainText('Padrón 4063')
})

test('Minas · pantalla pequeña y búsqueda por teclado', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/?datos=ide')
  await expect(page.getByText(/5\.?497 padrones/)).toBeVisible()
  await captura(page, 'minas-movil')
  await page.getByRole('button', { name: /IDE 2025 · Capas/ }).click()
  await page.getByRole('switch', { name: 'Ortofoto IDE 2025' }).click()
  await expect(page.getByRole('dialog', { name: /IDE 2025/ })).not.toBeVisible()
  await expect(page.locator('.vuelo-minas')).toHaveCount(0)
  const input = page.getByRole('searchbox')
  await input.fill('5053')
  await input.press('Enter')
  await expect(page.locator('.ficha')).toContainText('Catedral de la Inmaculada')
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 390)
  await page.getByRole('button', { name: 'Expandir panel' }).click()
  await expect(page.locator('.ficha')).toContainText('Manzana catastral10')
  const inicio = page.getByRole('button', { name: 'Iniciar trámite' })
  await inicio.scrollIntoViewIfNeeded()
  await captura(page, 'minas-ficha-calles-movil')
  await inicio.click()
  await expect(page.getByRole('dialog', { name: 'Acceso al visor' })).toBeVisible()
})

test('Minas · mosaico ampliado, descarga sin duplicados y ficha del museo', async ({ page }) => {
  await page.setViewportSize({ width: 1540, height: 980 })
  await page.goto('/?datos=ide', { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: /IDE 2025 · Capas/ }).click()
  await page.getByRole('button', { name: 'Ver cobertura' }).click()
  await expect(page.getByRole('dialog')).not.toBeVisible()
  await expect(page.locator('.map')).toHaveAttribute('data-features', '5497')
  const partes = page.locator('.vuelo-minas img.leaflet-tile-loaded')
  await expect(partes).toHaveCount(48)
  expect(
    await partes.evaluateAll((imgs) =>
      imgs.every((i) => (i as HTMLImageElement).naturalWidth === 320),
    ),
  ).toBe(true)
  await expect(page.locator('.notice')).toHaveCount(0)
  await captura(page, 'minas-ampliada')
  await page.getByTitle('Compartir', { exact: true }).click()
  const saved = page.waitForEvent('download')
  await page.getByText('Descargar padrones visibles').click()
  const geo = JSON.parse(await readFile(await (await saved).path(), 'utf8'))
  expect(geo.features).toHaveLength(5497)
  expect(new Set(geo.features.map((f: { id: number }) => f.id)).size).toBe(5497)
  await page.getByRole('button', { name: 'Cerrar enlace' }).click()
  await page.getByRole('button', { name: 'Ver todos (7)' }).click()
  await page
    .locator('.atajos-minas')
    .getByRole('button', { name: /Museo Stelio Belloni/ })
    .click()
  await expect(page.locator('.ficha')).toContainText('Padrón 5880')
  await expect(page.locator('.ficha')).toContainText('627 m²')
  await expect(page.locator('.vuelo-minas img.leaflet-tile-loaded').first()).toHaveJSProperty(
    'naturalWidth',
    640,
  )
})

test('Minas · numeración opcional, escala y sincronización de los dos paneles', async ({
  page,
}) => {
  const peticiones: string[] = []
  page.on('request', (r) => {
    if (r.url().endsWith('/minas/puertas.json')) peticiones.push(r.url())
  })
  await page.goto('/?datos=ide', { waitUntil: 'networkidle' })
  expect(peticiones).toHaveLength(0)
  const numeros = page.getByRole('switch', { name: 'Números de puerta', exact: true })
  await numeros.click()
  const lienzo = page.locator('canvas[data-puertas]')
  await expect(lienzo).toHaveAttribute('data-puertas', /^[1-9]\d+$/)
  await page.getByTitle('Acercar').click()
  await expect(lienzo).toHaveAttribute('data-puertas', /^[1-9]\d+$/)
  await expect(page.locator('.map')).toHaveAttribute('data-features', /^[1-9]\d+$/)
  await expect(page.locator('.vuelo-minas img.leaflet-tile-loaded').first()).toHaveCSS(
    'opacity',
    '1',
  )
  await captura(page, 'minas-puertas')
  await page.getByTitle('Alejar').click()
  await page.getByTitle('Alejar').click()
  await expect(lienzo).toHaveCount(0)
  await expect(numeros).toBeChecked()
  await page.getByRole('button', { name: /IDE 2025 · Capas/ }).click()
  const derecho = page.getByRole('switch', { name: 'Mostrar Números de puerta' })
  await expect(derecho).toBeChecked()
  await expect(derecho).toContainText('Acercá el mapa')
  await derecho.click()
  await expect(numeros).not.toBeChecked()
  expect(peticiones).toHaveLength(1)
})
