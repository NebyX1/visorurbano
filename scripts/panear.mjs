// Ensayo de navegación con teclado en la SPA local. Usa el Chromium de Playwright.
import { createRequire } from 'node:module'
import { setTimeout as esperar } from 'node:timers/promises'

const { chromium } = createRequire(new URL('../frontend/package.json', import.meta.url))(
  '@playwright/test',
)
const base = 'http://127.0.0.1:8189'
const entorno = await fetch(base + '/api/v1/ready').then((r) => r.json())
if (!entorno.ensayo) throw new Error('Se requiere una instancia de ensayo.')
const navegador = await chromium.launch({ headless: true })
try {
  const pagina = await navegador.newPage({ viewport: { width: 1440, height: 900 } })
  const cdp = await pagina.context().newCDPSession(pagina)
  await cdp.send('Performance.enable')
  const esCapa = (r) => r.url().includes('/elementos?')
  const datos = {
    movimientos: 0,
    solicitudes: 0,
    correctas: 0,
    fallidas: 0,
    canceladas: 0,
    erroresJS: 0,
  }
  const ventanas = new Set()
  pagina.on('request', (r) => {
    if (esCapa(r)) {
      datos.solicitudes++
      ventanas.add(new URL(r.url()).searchParams.get('bbox'))
    }
  })
  pagina.on('response', (r) => {
    if (esCapa(r)) {
      if (r.ok() || r.status() === 304) datos.correctas++
      else datos.fallidas++
    }
  })
  pagina.on('requestfailed', (r) => {
    if (esCapa(r)) {
      if (r.failure()?.errorText.includes('ABORTED')) datos.canceladas++
      else datos.fallidas++
    }
  })
  pagina.on('pageerror', () => datos.erroresJS++)
  await pagina.goto(base)
  const mapa = pagina.locator('.leaflet-container')
  await mapa.waitFor({ state: 'visible' })
  await mapa.focus()
  await esperar(1400)
  if (!datos.correctas) throw new Error('Sin tráfico de capas inicial.')
  console.log(JSON.stringify({ chromium: navegador.version(), fecha: new Date(), inicio: datos }))
  const inicio = performance.now()
  async function muestra() {
    await cdp.send('HeapProfiler.collectGarbage')
    const { metrics } = await cdp.send('Performance.getMetrics')
    const metricas = Object.fromEntries(metrics.map((m) => [m.name, m.value]))
    console.log(
      JSON.stringify({
        segundos: Math.round((performance.now() - inicio) / 1000),
        ...datos,
        ventanas: ventanas.size,
        heapMiB: +(metricas.JSHeapUsedSize / 2 ** 20).toFixed(2),
        nodos: metricas.Nodes,
        listeners: metricas.JSEventListeners,
        canvas: await mapa.locator('canvas').count(),
      }),
    )
  }
  await muestra()
  const teclas = ['ArrowUp', 'ArrowRight', 'ArrowDown', 'ArrowLeft']
  for (let n = 0; n < 300; n++) {
    await pagina.keyboard.press(teclas[n % teclas.length])
    datos.movimientos++
    await esperar(Math.max(0, inicio + (n + 1) * 2000 - performance.now()))
    if (datos.movimientos % 30 === 0) await muestra()
  }
  if (ventanas.size < 4 || datos.correctas < datos.movimientos || datos.erroresJS)
    process.exitCode = 1
} finally {
  await navegador.close()
}
