import L from 'leaflet'
import type { Layer } from './api'
type Way = [string, string, [number, number][]]
type Drawn = [string, string, L.Point[]]
type Puerta = [number, number, string]
type Opciones = { foto: boolean; sitios: boolean; sinFondo: boolean; puertas?: Layer }

let cargaPuertas: Promise<Puerta[]> | undefined
function cargarPuertas() {
  cargaPuertas ??= fetch('/minas/puertas.json').then((r) => {
    if (!r.ok) throw new Error()
    return r.json()
  })
  return cargaPuertas
}
const land: Record<string, string> = {
  urbano: '#e9e9e5',
  parque: '#b6deac',
  verde: '#cfe5bc',
  edificio: '#d6d5cf',
  agua: '#98d4e6',
}
const primary = /^(primary|trunk|secondary)/
const walk = /^(path|footway|cycleway|track|service|steps)/
const abbreviate = (n: string) =>
  n
    .replace('Avenida ', 'Av. ')
    .replace('General ', 'Gral. ')
    .replace('Doctor ', 'Dr. ')
    .replace('Brigadier ', 'Brig. ')
function line(ctx: CanvasRenderingContext2D, ps: L.Point[]) {
  ctx.beginPath()
  ps.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)))
}
function mid(ps: L.Point[]) {
  let total = 0
  const segs = ps.slice(1).map((q, i) => {
    const a = ps[i]
    const d = a.distanceTo(q)
    total += d
    return { d, a, q }
  })
  let t = total / 2
  for (const { d, a, q } of segs) {
    if (t <= d && d) {
      const p = a.add(q.subtract(a).multiplyBy(t / d))
      const theta = Math.atan2(q.y - a.y, q.x - a.x)
      return {
        p,
        angle: Math.abs(theta) > Math.PI / 2 ? theta + Math.PI : theta,
        len: total,
      }
    }
    t -= d
  }
  return { p: ps[0], angle: 0, len: 0 }
}

const icons: Record<string, [string, string]> = {
  'poi-park': ['#43936b', '♠'],
  'poi-stadium': ['#47956f', '●'],
  'poi-hospital': ['#d76068', '✚'],
  'poi-place_of_worship': ['#7970ab', '✝'],
  'poi-theatre': ['#9072bd', '★'],
  'poi-museum': ['#9670b5', '◆'],
  'poi-townhall': ['#447aca', '▥'],
  'poi-university': ['#627a9d', '◆'],
  'poi-bus_station': ['#428ac1', '●'],
}
export function installBase(
  map: L.Map,
  err: (s: string) => void,
  { foto, sitios, sinFondo, puertas }: Opciones,
) {
  const ctxCanvas = L.DomUtil.create(
    'canvas',
    'base-canvas leaflet-zoom-hide',
    map.getPane('tilePane'),
  )
  // Dibujar los textos entre el parcelario y los marcadores de geositios.
  const pane = map.getPane('etiquetas') ?? map.createPane('etiquetas')
  pane.style.zIndex = '550'
  const labels = L.DomUtil.create('canvas', 'base-canvas leaflet-zoom-hide', pane)
  const saved: Record<string, Way[]> = { vacio: [] }
  let direcciones: Puerta[] = []
  let avisoPuertas = ''
  let controller: AbortController | undefined
  let pending = ''
  const paint = () => {
    const z = map.getZoom(),
      size = map.getSize(),
      bounds = map.getBounds()
    const key = sinFondo
      ? 'vacio'
      : bounds.intersects([
            [-34.43, -55.302],
            [-34.323, -55.174],
          ])
        ? 'minas'
        : bounds.intersects([
              [-33.51, -54.6],
              [-33.4, -54.47],
            ])
          ? 'varela'
          : ''
    if (pending && key !== pending) {
      controller?.abort()
      pending = ''
    }
    const dpr = Math.min(devicePixelRatio || 1, 2)
    ctxCanvas.width = size.x * dpr
    ctxCanvas.height = size.y * dpr
    ctxCanvas.style.width = size.x + 'px'
    ctxCanvas.style.height = size.y + 'px'
    L.DomUtil.setPosition(ctxCanvas, map.containerPointToLayerPoint([0, 0]))
    labels.width = ctxCanvas.width
    labels.height = ctxCanvas.height
    labels.style.width = ctxCanvas.style.width
    labels.style.height = ctxCanvas.style.height
    L.DomUtil.setPosition(labels, map.containerPointToLayerPoint([0, 0]))
    let ctx = ctxCanvas.getContext('2d')!
    ctx.scale(dpr, dpr)
    if (!sinFondo) {
      ctx.fillStyle = '#eef0e6'
      ctx.fillRect(0, 0, size.x, size.y)
    }
    delete labels.dataset.puertas
    if (!key || z < 12) {
      err(z < 12 ? '' : 'Sin callejero local en esta zona')
      return
    }
    if (!saved[key]) {
      if (!pending) {
        pending = key
        controller = new AbortController()
        const { signal } = controller
        fetch('/' + key + '.json', { signal })
          .then((r) => r.json())
          .then((rows) => {
            if (!signal.aborted) {
              saved[key] = rows
              pending = ''
              paint()
            }
          })
          .catch(() => {
            if (!signal.aborted) {
              pending = ''
              err('Callejero no disponible. Podés seguir consultando padrones.')
            }
          })
      }
      return
    }
    err(avisoPuertas)
    const rows: Drawn[] = []
    const visible = bounds.pad(0.22)
    for (const [k, n, pts] of saved[key]) {
      if (
        !pts.some(([x, y]) => visible.contains([y, x])) &&
        !['urbano', 'rio', 'verde'].includes(k)
      )
        continue
      const projected = pts.map(([x, y]) =>
        map
          .project([y, x], z)
          .subtract(map.getPixelOrigin())
          .subtract(map.containerPointToLayerPoint([0, 0])),
      )
      rows.push([k, n, projected])
    }
    ctx.lineJoin = 'round'
    ctx.lineCap = 'round'
    for (const k of Object.keys(land))
      for (const [kind, , ps] of rows) {
        if (k === kind) {
          line(ctx, ps)
          ctx.fillStyle = land[k]
          ctx.fill()
        }
      }
    const roads = rows.filter(
      ([k]) => !land[k] && !k.startsWith('poi') && k !== 'rio' && k !== 'tren',
    )
    const streets = roads.toSorted(([a], [b]) => Number(primary.test(a)) - Number(primary.test(b)))
    const scale = Math.max(0.28, Math.min(4, 2 ** ((z - 15) * 0.69)))
    for (const [k, , ps] of rows)
      if (k === 'rio' || k === 'tren') {
        line(ctx, ps)
        ctx.strokeStyle = k === 'rio' ? '#91cede' : '#bfbfb9'
        ctx.lineWidth = (k === 'rio' ? 4.5 : 2) * scale
        ctx.stroke()
      }
    for (const outline of [true, false])
      for (const [k, , ps] of streets) {
        if (z < 14 && walk.test(k)) continue
        line(ctx, ps)
        const major = primary.test(k)
        ctx.strokeStyle = outline ? (major ? '#e5c77b' : '#dadad6') : major ? '#ffe2a4' : '#fff'
        ctx.lineWidth =
          (major ? 9 : k === 'tertiary' ? 7.8 : walk.test(k) ? 2.2 : 5.9) * scale +
          (outline ? 1.6 : 0)
        ctx.stroke()
      }
    ctx = labels.getContext('2d')!
    ctx.scale(dpr, dpr)
    ctx.lineJoin = 'round'
    ctx.lineCap = 'round'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    const used: number[][] = []
    if (sitios) {
      const contenedor = map.getContainer()
      const origen = contenedor.getBoundingClientRect()
      for (const nodo of contenedor.querySelectorAll('.punto-minas, .punto-minas > span')) {
        const caja = nodo.getBoundingClientRect()
        if (!caja.width) continue
        used.push([
          caja.left - origen.left + caja.width / 2,
          caja.top - origen.top + caja.height / 2,
          caja.width / 2,
          caja.height / 2,
        ])
      }
    }
    function reserve(x: number, y: number, w: number, h: number) {
      if (
        x < 1 ||
        x > size.x ||
        y < 1 ||
        y > size.y ||
        used.some(([a, b, c, d]) => Math.abs(a - x) < c + w && Math.abs(b - y) < d + h)
      )
        return false
      used.push([x, y, w, h])
      return true
    }
    function label(s: string, x: number, y: number, color: string) {
      ctx.lineWidth = 4
      ctx.strokeStyle = foto ? 'rgba(17,28,41,.76)' : 'rgba(255,255,255,.96)'
      ctx.strokeText(s, x, y)
      ctx.fillStyle = foto ? 'white' : color
      ctx.fillText(s, x, y)
    }
    for (const [k, n, [p]] of rows)
      if (k === 'poi-city' || k === 'poi-town') {
        if (z > 15) continue
        ctx.font = '650 25px Inter Variable, sans-serif'
        if (reserve(p.x, p.y, 44, 17)) label(n, p.x, p.y, '#495564')
      }
    for (const [k, n, [p]] of rows) {
      if (
        sitios ||
        z > 17 ||
        !icons[k] ||
        z < 14 ||
        (!/park|hospital|townhall|stadium|theatre|bus_station/.test(k) && z < 16)
      )
        continue
      const [color, mark] = icons[k]
      const title = n
        .replace('Intendencia Departamental de Lavalleja', 'Intendencia de Lavalleja')
        .replace('Estadio Municipal Juan Antonio Lavalleja', 'Estadio Municipal')
        .replace('Catedral Inmaculada Concepción', 'Catedral de Minas')
      ctx.font = '600 11.5px Inter Variable, sans-serif'
      if (!reserve(p.x, p.y + 7, ctx.measureText(title).width / 2 + 7, 21)) continue
      ctx.beginPath()
      ctx.arc(p.x, p.y, 9, 0, Math.PI * 2)
      ctx.fillStyle = color
      ctx.fill()
      ctx.strokeStyle = 'white'
      ctx.lineWidth = 1.6
      ctx.stroke()
      label(title, p.x, p.y + 18, color)
      ctx.font = 'bold 12px Segoe UI Symbol, sans-serif'
      ctx.fillStyle = 'white'
      ctx.fillText(mark, p.x, p.y + 0.4)
    }
    const names = new Map<string, L.Point[]>()
    for (const [k, n, ps] of streets.toReversed()) {
      if (!n || walk.test(k) || (z < 14 && !primary.test(k))) continue
      const middle = mid(ps)
      let { p, angle } = middle
      const s = abbreviate(n)
      ctx.font =
        (primary.test(k) ? '600 ' : '500 ') +
        (z >= 16 ? 11.5 : 10.5) +
        'px Inter Variable, sans-serif'
      const w = ctx.measureText(s).width
      if (middle.len < w * 0.8) continue
      if (p.x < 0 || p.y < 0 || p.x > size.x || p.y > size.y) {
        const inside = ps.filter((q) => q.x > 0 && q.x < size.x && q.y > 0 && q.y < size.y)
        if (inside.length < 2) continue
        ;({ p, angle } = mid(inside))
      }
      const drawn = names.get(s) || []
      if (
        drawn.some((q) => q.distanceTo(p) < 270) ||
        !reserve(
          p.x,
          p.y,
          (Math.abs(Math.cos(angle)) * w) / 2 + 8,
          (Math.abs(Math.sin(angle)) * w) / 2 + 6,
        )
      )
        continue
      names.set(s, [...drawn, p])
      ctx.save()
      ctx.translate(p.x, p.y)
      ctx.rotate(angle)
      label(s, 0, 0, primary.test(k) ? '#826641' : '#6d747a')
      ctx.restore()
    }
    // Las calles tienen prioridad. A mayor escala caben más números en la manzana.
    if (puertas && z >= puertas.zoom_min) {
      let cantidad = 0
      ctx.font = '720 ' + (z >= 19 ? 12 : 11) + 'px Inter Variable, sans-serif'
      ctx.globalAlpha = puertas.opacidad
      ctx.fillStyle = puertas.color
      ctx.strokeStyle = 'rgba(255,255,255,.96)'
      ctx.lineWidth = 3.5
      for (const [lat, lon, puerta] of direcciones) {
        if (!bounds.contains([lat, lon])) continue
        const { x, y } = map.latLngToContainerPoint([lat, lon])
        if (!reserve(x, y, ctx.measureText(puerta).width / 2 + 9, 13)) continue
        ctx.strokeText(puerta, x, y)
        ctx.fillText(puerta, x, y)
        cantidad++
      }
      labels.dataset.puertas = String(cantidad)
    }
  }
  if (puertas) {
    cargarPuertas()
      .then((datos) => {
        if (!labels.isConnected) return
        direcciones = datos
        paint()
      })
      .catch(() => {
        cargaPuertas = undefined
        avisoPuertas = 'No se pudieron cargar los números de puerta de la IDE.'
        if (labels.isConnected) err(avisoPuertas)
      })
  }
  // invalidateSize ya emite moveend. Escuchar resize duplicaría el pintado al plegar.
  map.on('moveend', paint)
  paint()
  return () => {
    map.off('moveend', paint)
    controller?.abort()
    ctxCanvas.remove()
    labels.remove()
  }
}
