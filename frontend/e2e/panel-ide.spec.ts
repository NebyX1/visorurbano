import { expect, test, type Page } from '@playwright/test'

function controles(page: Page) {
  const panel = page.getByRole('dialog', { name: /IDE 2025/ })
  return {
    abrir: page.getByRole('button', { name: /IDE 2025 · Capas/ }),
    panel,
    capas: panel.getByRole('tab', { name: 'Capas' }),
    leyenda: panel.getByRole('tab', { name: 'Simbología' }),
    foto: panel.getByRole('switch', { name: 'Ortofoto IDE 2025' }),
    imagen: page.locator('.vuelo-minas img.leaflet-tile-loaded').first(),
  }
}

async function captura(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready)
  await page.getByRole('dialog').evaluate(async (d) => {
    await Promise.all(d.getAnimations().map((a) => a.finished))
    await Promise.all(Array.from(d.querySelectorAll('img'), (img) => img.decode()))
  })
  await page.screenshot({
    path: '../docs/manuales/capturas/' + nombre + '.png',
    animations: 'disabled',
  })
}

test('Panel IDE · acceso inicial, teclado, opacidad y capas sincronizadas', async ({ page }) => {
  const { abrir, panel, capas, leyenda, foto, imagen } = controles(page)
  await page.goto('/')
  await expect(abrir).toHaveAttribute('aria-expanded', 'false')
  await expect(imagen).toHaveCount(0)
  await abrir.press('Enter')
  await expect(abrir).toHaveAttribute('aria-expanded', 'true')
  await expect(capas).toBeFocused()
  await foto.click()
  await expect(imagen).toBeVisible()
  await expect(page).toHaveURL(/\/$/)
  await panel.getByRole('link', { name: 'Cambiar a los padrones de Catastro' }).click()
  await expect(page).toHaveURL(/datos=ide$/)
  await expect(imagen).toHaveJSProperty('naturalWidth', 640)
  await abrir.click()
  await expect(foto).toBeChecked()
  await captura(page, 'minas-panel-ide')
  await page.getByTitle('Acercar').click()
  await expect(panel).toBeVisible()
  await page.getByTitle('Alejar').click()
  await capas.focus()
  await capas.press('ArrowRight')
  await expect(leyenda).toHaveAttribute('aria-selected', 'true')
  await expect(panel.getByText('Padrón seleccionado')).toBeVisible()
  await leyenda.press('ArrowLeft')
  await expect(capas).toHaveAttribute('aria-selected', 'true')
  await panel.getByRole('slider').press('ArrowLeft')
  await expect(page.locator('.vuelo-minas')).toHaveCSS('opacity', '0.95')
  await panel.getByRole('switch', { name: 'Mostrar Geositios' }).click()
  await expect(page.locator('.punto-minas')).toHaveCount(0)
  await foto.click()
  await expect(imagen).toHaveCount(0)
  await page.keyboard.press('Escape')
  await expect(panel).not.toBeVisible()
  await expect(abrir).toBeFocused()
  await expect(page.getByRole('switch', { name: 'Geositios', exact: true })).not.toBeChecked()
  await expect(page.getByRole('switch', { name: 'Foto aérea · 2025' })).not.toBeChecked()
  await abrir.click()
  await panel.getByRole('button', { name: 'Centrar en la ortofoto' }).click()
  await expect(panel).not.toBeVisible()
  await expect(imagen).toBeVisible()
})

test('Panel IDE · acceso en pantalla completa y recuperación desde fuera de cobertura', async ({
  page,
}) => {
  const { abrir, panel, imagen } = controles(page)
  await page.goto('/?datos=ide&mapa=-33.454,-54.534,16', { waitUntil: 'networkidle' })
  await page.getByTitle('Pantalla completa').click()
  await expect(abrir).toBeVisible()
  await abrir.click()
  await panel.getByRole('button', { name: 'Centrar en la ortofoto' }).click()
  await expect(imagen).toBeInViewport()
  await expect(page.locator('.map')).toHaveAttribute('data-features', /^[1-9]\d+$/)
})

test('Panel IDE · conserva la ficha y la posición al comparar foto y calles', async ({ page }) => {
  const { abrir, panel, foto, imagen } = controles(page)
  await page.goto('/?datos=ide&numero=4063', { waitUntil: 'networkidle' })
  const ficha = page.getByRole('heading', { name: 'Padrón 4063' })
  await expect(ficha).toBeVisible()
  const texto = await page.locator('.ficha').innerText()
  const limites = await imagen.boundingBox()
  await abrir.click()
  await foto.click()
  await expect(imagen).toHaveCount(0)
  expect(await page.locator('.ficha').innerText()).toBe(texto)
  await expect(page.getByRole('button', { name: 'Iniciar trámite' })).toBeVisible()
  await expect(page.getByRole('link', { name: /Descargar ficha PDF/ })).toHaveAttribute(
    'href',
    /\/ficha.pdf\?datos=ide$/,
  )
  await foto.click()
  await expect(imagen).toBeVisible()
  expect(await imagen.boundingBox()).toEqual(limites)
  await expect(ficha).toBeVisible()
  await page.getByRole('button', { name: 'Plegar panel IDE' }).click()
  await expect(panel).not.toBeVisible()
  await page.getByTitle('Ocultar panel').click()
  await abrir.click()
  await panel.getByRole('button', { name: 'Cerrar panel IDE' }).click()
  await expect(abrir).toBeFocused()
})

test('El fondo conserva las fichas 1514 y 1238, su normativa y los trámites', async ({ page }) => {
  const { abrir, panel, foto, imagen } = controles(page)
  for (const numero of ['1514', '1238']) {
    const r = await page.request.get('/api/v1/padrones?localidad=Minas&q=' + numero)
    const { id } = (await r.json()).items.find((p: { numero: string }) => p.numero === numero)
    await page.goto('/?padron=' + id, { waitUntil: 'networkidle' })
    const ficha = page.locator('.ficha')
    await expect(ficha).toContainText('Padrón ' + numero)
    await expect(ficha).toContainText('Normativa')
    const texto = await ficha.innerText()
    const url = page.url()
    await abrir.click()
    await foto.click()
    await expect(imagen).toBeVisible()
    await panel.getByRole('button', { name: 'Cerrar panel IDE' }).click()
    expect(await ficha.innerText()).toBe(texto)
    await page.getByRole('button', { name: 'Mapa base' }).click()
    await page.getByRole('button', { name: 'Calles', exact: true }).click()
    await expect(imagen).toHaveCount(0)
    expect(await ficha.innerText()).toBe(texto)
    await expect(page).toHaveURL(url)
    await ficha.getByRole('button', { name: 'Iniciar trámite' }).click()
    await expect(page.getByRole('dialog', { name: 'Acceso al visor' })).toBeVisible()
  }
})

test('Panel IDE · celular, vista pequeña y cierre al elegir una base', async ({ page }) => {
  const { abrir, panel, foto, imagen, leyenda, capas } = controles(page)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/?datos=ide')
  await abrir.click()
  await expect(panel).toBeVisible()
  await captura(page, 'minas-panel-movil')
  const posicion = await leyenda.boundingBox()
  await leyenda.click()
  await expect(panel.getByText('Padrón seleccionado')).toBeVisible()
  expect(await leyenda.boundingBox()).toEqual(posicion)
  await capas.click()
  await expect(foto).toBeVisible()
  await foto.click()
  await expect(panel).not.toBeVisible()
  await expect(imagen).toHaveCount(0)
  await abrir.click()
  await foto.click()
  await expect(imagen).toBeVisible()
  await abrir.click()
  await panel.getByRole('button', { name: 'Ver cobertura' }).click()
  await expect(panel).not.toBeVisible()
  await expect(page.locator('.vuelo-minas img.leaflet-tile-loaded')).toHaveCount(48)
  await expect(imagen).toHaveJSProperty('naturalWidth', 320)
  for (const [width, height] of [
    [320, 568],
    [360, 740],
    [768, 1024],
    [844, 390],
    [1280, 720],
    [1440, 900],
  ]) {
    await page.setViewportSize({ width, height })
    await expect(abrir).toBeInViewport({ ratio: 1 })
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', width)
    await abrir.click()
    await expect(foto).toBeInViewport()
    await page.keyboard.press('Escape')
    await expect(panel).not.toBeVisible()
  }
})

test('Paneles · desplazamiento de entrada y salida sin perder la búsqueda ni las capas', async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.goto('/?datos=ide', { waitUntil: 'networkidle' })
  const buscador = page.getByRole('searchbox')
  await buscador.fill('Lavalleja 572')
  const mapa = page.locator('.map')
  await expect(mapa).toHaveAttribute('data-features', /^[1-9]\d*$/)

  async function deslizar(boton: string, hoja: string, lado: 'izquierda' | 'derecha') {
    await page.locator(boton).click()
    const paso = await page.locator(hoja).evaluate(async (el) => {
      const movimiento = el
        .getAnimations()
        .find((a) => a instanceof CSSTransition && a.transitionProperty === 'transform')!
      const duracion = Number(movimiento.effect!.getTiming().duration)
      // Inspeccionamos un punto intermedio sin depender del tiempo de un fotograma.
      movimiento.currentTime = duracion * 0.4
      const { left, right } = el.getBoundingClientRect()
      await movimiento.finished
      return { duracion, left, right }
    })
    const borde = lado === 'izquierda' ? 0 : page.viewportSize()!.width
    expect(paso.duracion).toBeGreaterThanOrEqual(450)
    expect(paso.left).toBeLessThan(borde)
    expect(paso.right).toBeGreaterThan(borde)
    await expect(mapa).toHaveAttribute('data-features', /^[1-9]\d*$/)
  }

  await deslizar('.fold', 'aside', 'izquierda')
  await expect(page.locator('.scrollpanel')).toHaveJSProperty('inert', true)
  await expect(buscador).toBeHidden()
  await page.keyboard.press('Tab')
  await expect(page.locator('aside :focus')).toHaveCount(0)
  await expect(mapa).toHaveJSProperty('clientWidth', 1440)
  await deslizar('.fold', 'aside', 'izquierda')
  await expect(buscador).toHaveValue('Lavalleja 572')
  await expect(mapa).toHaveJSProperty('clientWidth', 1440)
  await deslizar('.pestana-ide', '.panel-ide', 'derecha')
  await deslizar('.plegar-ide', '.panel-ide', 'derecha')
  await expect(controles(page).abrir).toBeFocused()
})

test('Buscador · la foto, los padrones y la plaza permanecen fijos durante todo el recorrido', async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  const consultas: string[] = []
  page.on('request', (req) => {
    if (req.url().includes('/elementos?')) consultas.push(req.url())
  })
  for (const [width, height] of [
    [1340, 876],
    [390, 844],
  ]) {
    await page.setViewportSize({ width, height })
    await page.goto('/?datos=ide', { waitUntil: 'networkidle' })
    const fijas = page.locator(
      '.map, .leaflet-overlay-pane canvas, .punto-minas[title="Plaza Libertad"]',
    )
    await expect(fijas).toHaveCount(3)
    const teselas = page.locator('.vuelo-minas img.leaflet-tile-loaded')
    const referencias = fijas.or(teselas)
    const foto = await teselas.evaluateAll((imgs) => {
      const cajas = imgs.map((i) => i.getBoundingClientRect())
      return {
        izquierda: Math.min(...cajas.map((c) => c.left)),
        derecha: Math.max(...cajas.map((c) => c.right)),
        arriba: Math.min(...cajas.map((c) => c.top)),
        abajo: Math.max(...cajas.map((c) => c.bottom)),
      }
    })
    expect(foto.izquierda).toBeLessThanOrEqual(0)
    expect(foto.derecha).toBeGreaterThanOrEqual(width)
    expect(foto.arriba).toBeLessThanOrEqual(0)
    expect(foto.abajo).toBeGreaterThanOrEqual(height)
    const antes = await referencias.evaluateAll((nodos) =>
      nodos.map((nodo) => nodo.getBoundingClientRect().toJSON()),
    )
    consultas.length = 0
    for (const accion of ['Ocultar panel', 'Abrir buscador']) {
      await page.getByTitle(accion).click()
      const cambio = await referencias.evaluateAll(async (nodos, original) => {
        const hoja = document.querySelector('aside')!
        do {
          await new Promise(requestAnimationFrame)
          const actual = nodos.map((nodo) => nodo.getBoundingClientRect().toJSON())
          if (JSON.stringify(actual) !== JSON.stringify(original)) return actual
        } while (hoja.getAnimations().length)
        return null
      }, antes)
      expect(cambio, accion + ' en ' + width + ' px').toBeNull()
    }
    expect(consultas).toEqual([])
  }
})

test('Paneles · movimiento reducido y controles libres en pantallas angostas', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.setViewportSize({ width: 831, height: 560 })
  await page.goto('/?datos=ide', { waitUntil: 'networkidle' })
  const { abrir, panel, capas } = controles(page)
  await abrir.click()
  await expect(capas).toBeFocused()
  await expect(panel).toHaveCSS('transition-duration', '0s')
  const zoom = (await page.locator('.navigation').boundingBox())!
  const tirador = (await page.locator('.plegar-ide').boundingBox())!
  expect(zoom.x + zoom.width).toBeLessThan(tirador.x)
  await page.keyboard.press('Escape')
  await expect(abrir).toBeFocused()

  await page.setViewportSize({ width: 390, height: 844 })
  const plegar = page.locator('.fold')
  await plegar.click()
  await expect(page.locator('aside')).toHaveCSS('transition-duration', '0s')
  const base = (await page.locator('.base').boundingBox())!
  const abrirBuscador = (await plegar.boundingBox())!
  expect(base.y + base.height).toBeLessThan(abrirBuscador.y)
  await page.locator('.base').click()
  await expect(page.getByRole('button', { name: 'Calles', exact: true })).toBeVisible()
  await plegar.click()
  await expect(page.getByRole('searchbox')).toBeInViewport()
})
