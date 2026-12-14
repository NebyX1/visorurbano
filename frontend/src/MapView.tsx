import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import type { Feature, FeatureCollection, MultiPolygon } from 'geojson'
import {
  Check,
  Copy,
  Download,
  House,
  LocateFixed,
  Maximize,
  Minimize,
  Minus,
  Plus,
  Printer,
  Ruler,
  Share2,
  X,
  Trash2,
  Layers,
} from 'lucide-react'
import { api, message, number, prefix, type Detail, type Layer, type Results } from './api'
import { installBase } from './streets'
import { enlaceFicha, teselasMinas, nombreCorto, proyecto, vueloMinas } from './Minas'
import { PanelIDE, colorCapa, colorSeleccion } from './PanelIDE'
import minas from './minas.json'
import 'leaflet/dist/leaflet.css'

// Área esférica aproximada del dibujo, siempre separada de la oficial y del cálculo de PostGIS.
export function surface(points: L.LatLng[]) {
  const rad = Math.PI / 180
  const sum = points.reduce((sum, a, i) => {
    const b = points[(i + 1) % points.length]
    return sum + (b.lng - a.lng) * rad * (Math.sin(a.lat * rad) + Math.sin(b.lat * rad))
  }, 0)
  return (Math.abs(sum) * 6371008.8 ** 2) / 2
}
function save(file: string, value: unknown) {
  const href = URL.createObjectURL(
    new Blob([JSON.stringify(value)], { type: 'application/geo+json' }),
  )
  const link = document.createElement('a')
  link.href = href
  link.download = file + '.geojson'
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(href), 1000)
}
const home: L.LatLngTuple = [-34.37685, -55.23645]
const [oeste, sur, este, norte] = minas.hoja
const cobertura = L.latLngBounds([sur, oeste], [norte, este])

// Para la muestra ampliada, repartir la consulta en ventanas de unas pocas
// manzanas. El servidor devuelve polígonos enteros y admite hasta 1500 por pedido.
function ventanasMinas(bounds: L.LatLngBounds) {
  const o = Math.max(oeste, bounds.getWest())
  const s = Math.max(sur, bounds.getSouth())
  const e = Math.min(este, bounds.getEast())
  const n = Math.min(norte, bounds.getNorth())
  if (e <= o || n <= s) return []
  const columnas = Math.ceil((e - o) / 0.0074)
  const filas = Math.ceil((n - s) / 0.005)
  const cajas: string[] = []
  for (let i = 0; i < columnas; i++) {
    const x = (k: number) => o + ((e - o) * k) / columnas
    for (let j = 0; j < filas; j++) {
      const y = (k: number) => s + ((n - s) * k) / filas
      cajas.push([x(i), y(j), x(i + 1), y(j + 1)].join(','))
    }
  }
  return cajas
}

async function elementos(
  capa: Layer,
  bounds: L.LatLngBounds,
  zoom: number,
  signal?: AbortSignal,
): Promise<FeatureCollection> {
  const cajas = capa.id === 'ide-minas' ? ventanasMinas(bounds) : [bounds.toBBoxString()]
  const lotes = await Promise.all(
    cajas.map((bbox) => {
      const parametros = new URLSearchParams({
        bbox,
        zoom: String(zoom),
        version: String(capa.version),
      })
      return api<FeatureCollection>(
        '/capas/' + capa.id + '/elementos?' + parametros,
        'GET',
        undefined,
        signal,
      )
    }),
  )
  // Las parcelas sobre un borde se dibujan y se exportan una única vez.
  if (lotes.length === 1) return lotes[0]
  const unicos = new Map<Feature['id'], Feature>()
  for (const lote of lotes) {
    for (const elemento of lote.features) unicos.set(elemento.id, elemento)
  }
  return { type: 'FeatureCollection', features: Array.from(unicos.values()) }
}

// Leaflet mantiene el lienzo completo. El área libre se usa al navegar o exportar,
// nunca para desplazar el mapa al abrir o cerrar el buscador.
function areaVisible(map: L.Map) {
  const { x, y } = map.getSize()
  const atlas = map.getContainer().parentElement!
  if (atlas.closest('.collapsed')) return L.bounds([0, 0], [x, y])
  return L.bounds([Math.max(0, x - atlas.clientWidth), 0], [x, Math.min(y, atlas.clientHeight)])
}

function limitesVisibles(map: L.Map) {
  const area = areaVisible(map)
  return L.latLngBounds(
    map.containerPointToLatLng(area.getTopLeft()),
    map.containerPointToLatLng(area.getBottomRight()),
  )
}

function centrar(map: L.Map, punto: L.LatLngExpression, zoom: number) {
  const ajuste = map.getSize().divideBy(2).subtract(areaVisible(map).getCenter())
  map.setView(map.unproject(map.project(punto, zoom).add(ajuste), zoom), zoom)
}

function centroMinas(map: L.Map): L.LatLngTuple {
  const visible = areaVisible(map).getSize()
  // Reservar también la parte de la ortofoto que se verá al plegar el buscador.
  const { x, y } = map.getSize().subtract(visible.divideBy(2))
  const [o, s, e, n] = minas.hoja
  const margen = map.unproject(map.project([s, o], 18).add([x + 2, -y - 2]), 18)
  return [
    Math.min((s + n) / 2, Math.max(-34.37755, margen.lat)),
    Math.min((o + e) / 2, Math.max(visible.x < 660 ? -55.23775 : -55.23716, margen.lng)),
  ]
}
export function MapView({
  ide = false,
  ortofoto,
  cambiarCapa,
  layers,
  detail,
  onResults,
  zoomChanged,
}: {
  ide?: boolean
  ortofoto?: Layer
  cambiarCapa: (capa: Layer) => void
  layers: Layer[]
  detail?: Detail
  onResults: (r: Results) => void
  zoomChanged: (z: number) => void
}) {
  const host = useRef<HTMLDivElement>(null)
  const parcelario = ide ? 'ide-minas' : 'padrones'
  const foto = !!ortofoto?.visible
  const imagen = useRef<L.TileLayer | null>(null)
  const seleccion = useRef<L.GeoJSON | null>(null)
  const borde = useRef(colorSeleccion(foto))
  const [map, attach] = useState<L.Map>()
  const [zoom, setZoom] = useState(15)
  const puntos = layers.find((l) => l.id === 'ide-sitios' && l.visible && zoom >= l.zoom_min)
  const puertas = layers.find((l) => l.id === 'ide-puertas' && l.visible && zoom >= l.zoom_min)
  const [coord, setCoord] = useState<L.LatLng>(L.latLng(home))
  const [measure, setMeasure] = useState(false)
  const [polygon, areaMode] = useState(false)
  const [points, trace] = useState<L.LatLng[]>([])
  const [issue, report] = useState('')
  const [count, setCount] = useState(0)
  const [baseErr, baseError] = useState('')
  const [error, setError] = useState('')
  const [base, setBase] = useState('Calles')
  const [basePicker, showBase] = useState(false)
  const [full, setFull] = useState(false)
  const [link, setLink] = useState('')
  const [shared, setShared] = useState(false)
  const [copied, setCopied] = useState(false)
  const results = useRef(onResults)
  const changed = useRef(zoomChanged)
  useEffect(() => {
    results.current = onResults
    changed.current = zoomChanged
  })
  useEffect(() => {
    const [lat, lng, z] = (new URLSearchParams(location.search).get('mapa') || '')
      .split(',')
      .map(Number)
    const valid =
      lat >= -36 &&
      lat <= -30 &&
      lng >= -59 &&
      lng <= -53 &&
      Number.isInteger(z) &&
      z >= 8 &&
      z <= 20
    const m = L.map(host.current!, {
      maxBounds: [
        [-36.5, -59.5],
        [-29.5, -52.5],
      ],
      zoomControl: false,
      preferCanvas: true,
      minZoom: 8,
      maxZoom: 20,
      attributionControl: false,
      zoomAnimation: false,
      markerZoomAnimation: false,
    })
    centrar(m, valid ? [lat, lng] : ide ? centroMinas(m) : home, valid ? z : ide ? 18 : 15)
    const update = () => {
      setZoom(m.getZoom())
      setCoord(m.containerPointToLatLng(areaVisible(m).getCenter()))
      changed.current(m.getZoom())
    }
    m.on('moveend', update).on('mousemove', (e) => setCoord(e.latlng))
    update()
    const observer = new ResizeObserver(() => m.invalidateSize({ pan: false }))
    observer.observe(host.current!)
    L.control.scale({ imperial: false, position: 'bottomright', maxWidth: 100 }).addTo(m)
    attach(m)
    return () => {
      observer.disconnect()
      m.remove()
    }
  }, [ide])
  useEffect(() => {
    const sinFondo = base === 'Sin fondo'
    if (!map || (sinFondo && !puertas)) {
      baseError('')
      return
    }
    return installBase(map, baseError, { foto, sitios: !!puntos, puertas, sinFondo })
  }, [map, base, foto, puntos, puertas])
  useEffect(() => {
    if (!map || !foto) return
    const layer = L.tileLayer(teselasMinas, {
      pane: 'tilePane',
      // Leaflet sitúa el lienzo del callejero en 100 dentro de tilePane.
      zIndex: 150,
      className: 'vuelo-minas',
      // Evitar que el redondeo del borde XYZ solicite una tesela vecina exterior.
      bounds: cobertura.pad(-1e-8),
      // A menor escala, el vuelo ya ocuparía menos de 64 píxeles de ancho.
      minZoom: vueloMinas.zoom_min,
      minNativeZoom: 17,
      maxNativeZoom: 18,
      maxZoom: 20,
      noWrap: true,
      keepBuffer: 1,
    })
      .on('tileerror', () => report('No se pudo cargar una parte de la foto aérea de la IDE.'))
      .addTo(map)
    layer.getContainer()?.setAttribute('role', 'img')
    layer
      .getContainer()
      ?.setAttribute('aria-label', 'Ortofoto de Minas · IDE Uruguay, diciembre de 2025')
    imagen.current = layer
    return () => {
      imagen.current = null
      layer.remove()
    }
  }, [map, foto])
  useEffect(() => {
    imagen.current?.setOpacity(ortofoto?.opacidad ?? 1)
  }, [map, foto, ortofoto?.opacidad])
  useEffect(() => {
    if (!map || !puntos) return
    const sitios = L.layerGroup().addTo(map)
    for (const s of minas.sitios) {
      const texto = document.createElement('span')
      texto.textContent = nombreCorto(s.nombre)
      const icon = L.divIcon({
        className:
          'punto-minas' +
          (s.nombre === 'Plaza Libertad' || s.nombre.startsWith('Edificio Escuela')
            ? ' izquierda'
            : ''),
        iconSize: [18, 18],
        html: texto,
      })
      L.marker([s.lat, s.lon], {
        icon,
        title: s.nombre,
        opacity: puntos.opacidad,
        keyboard: !measure,
        interactive: !measure,
      })
        .on('click', () => {
          if (!s.numero) report(s.nombre + ' · Geositio sin padrón asociado en la muestra.')
          else map.fire('click', { latlng: L.latLng(s.lat, s.lon) })
        })
        .addTo(sitios)
    }
    return () => {
      sitios.remove()
    }
  }, [map, puntos, measure])
  useEffect(() => {
    if (!map) return
    const group = L.layerGroup().addTo(map)
    let req: AbortController | undefined
    let timer: number
    const cancel = () => {
      clearTimeout(timer)
      req?.abort()
    }
    const clear = () => {
      cancel()
      group.clearLayers()
      setCount(0)
    }
    const load = async () => {
      const z = map.getZoom()
      const { signal } = (req = new AbortController())
      const bounds = map.getBounds()
      const visible = layers.filter(
        (l) => l.visible && l.zoom_min <= z && (l.tipo === 'vector' || l.tipo === 'xyz'),
      )
      const features = await Promise.allSettled(
        visible.map((l) =>
          l.tipo === 'xyz' ? Promise.resolve(null) : elementos(l, bounds, z, signal),
        ),
      )
      if (signal.aborted) return
      // Al redimensionar el visor, conservamos el parcelario hasta tener su reemplazo.
      group.clearLayers()
      let problem = ''
      features.forEach((res, i) => {
        const l = visible[i]
        if (res.status === 'rejected') {
          problem = message(res.reason)
          return
        }
        if (!res.value) {
          L.tileLayer(prefix + '/capas/' + l.id + '/xyz/' + l.version + '/{z}/{x}/{y}.png', {
            opacity: l.opacidad,
          })
            .on('tileerror', () => {
              if (!signal.aborted) setError('Ortofoto sin cobertura')
            })
            .addTo(group)
          return
        }
        const small = l.id === parcelario
        const area = ['limites', 'localidades'].includes(l.id)
        L.geoJSON(res.value, {
          interactive: false,
          style: {
            color: colorCapa(l, foto),
            weight:
              ide && small
                ? z > 18
                  ? 1.6
                  : z > 16
                    ? 1
                    : 0.6
                : small
                  ? z > 16
                    ? 1.5
                    : 0.82
                  : 1.7,
            opacity: l.opacidad * (z <= 15 && small ? 0.5 : 1),
            fillOpacity:
              l.opacidad *
              (area && z >= 13
                ? 0
                : small && foto
                  ? 0.025
                  : small
                    ? 0.16
                    : l.id === 'zonas'
                      ? 0.65
                      : ide
                        ? 0.6
                        : 0.11),
            dashArray: area ? '6 5' : undefined,
          },
        }).addTo(group)
      })
      setCount(
        group
          .getLayers()
          .reduce((n, g) => n + (g instanceof L.GeoJSON ? g.getLayers().length : 0), 0),
      )
      setError(problem)
    }
    const schedule = () => {
      cancel()
      timer = window.setTimeout(load, 95)
    }
    map.on('movestart', clear).on('moveend', schedule)
    schedule()
    return () => {
      clear()
      map.off('movestart', clear).off('moveend', schedule)
      group.remove()
    }
  }, [map, layers, ide, parcelario, foto])
  // Cambiar el fondo solo ajusta el contraste. No volvemos a encuadrar la ficha.
  useEffect(() => {
    borde.current = colorSeleccion(foto)
    seleccion.current?.setStyle({ color: borde.current })
  }, [foto])
  useEffect(() => {
    if (!map || !detail) return
    let layer: L.GeoJSON | undefined
    const ctl = new AbortController()
    api<MultiPolygon>(
      '/padrones/' + detail.id + '/geometria' + (ide ? '?datos=ide' : ''),
      'GET',
      undefined,
      ctl.signal,
    )
      .then((geometry) => {
        if (ctl.signal.aborted) return
        layer = L.geoJSON(geometry, {
          interactive: false,
          style: {
            weight: ide ? 4 : 3,
            color: borde.current,
            fillColor: '#2582ff',
            fillOpacity: 0.54,
          },
        }).addTo(map)
        seleccion.current = layer
        const area = areaVisible(map)
        map.fitBounds(layer.getBounds(), {
          maxZoom: 19,
          paddingTopLeft: area.getTopLeft().add([45, 45]),
          paddingBottomRight: map.getSize().subtract(area.getBottomRight()).add([45, 45]),
          animate: false,
        })
        layer.bringToFront()
      })
      .catch((e) => {
        if (!ctl.signal.aborted) report(message(e))
      })
    return () => {
      ctl.abort()
      layer?.remove()
      seleccion.current = null
    }
  }, [map, detail?.id, detail?.version, ide])
  useEffect(() => {
    if (!map) return
    let ctl: AbortController | undefined
    const click = async (e: L.LeafletMouseEvent) => {
      report('')
      const { lng, lat } = e.latlng
      if (measure) {
        trace((p) => [...p, e.latlng])
        return
      }
      ctl?.abort()
      const { signal } = (ctl = new AbortController())
      try {
        const r = await api<Results>(
          '/padrones/identificar?lon=' + lng + '&lat=' + lat + (ide ? '&datos=ide' : ''),
          'GET',
          undefined,
          signal,
        )
        if (!signal.aborted) {
          if (r.total) results.current(r)
          else
            report(
              ide
                ? 'Este punto no pertenece a un padrón de la muestra de Minas.'
                : 'No hay padrones publicados en este punto.',
            )
        }
      } catch (e) {
        if (!signal.aborted) report(message(e))
      }
    }
    map.on('click', click)
    return () => {
      ctl?.abort()
      map.off('click', click)
    }
  }, [map, measure, ide])
  useEffect(() => {
    if (!map || !measure) return
    const g = L.layerGroup().addTo(map)
    const draw = (pts: L.LatLng[], opts: L.PolylineOptions) =>
      polygon && pts.length >= 3 ? L.polygon(pts, opts) : L.polyline(pts, opts)
    draw(points, {
      interactive: false,
      color: '#103f87',
      dashArray: '5 5',
    }).addTo(g)
    points.forEach((p) =>
      L.circleMarker(p, {
        radius: 4,
        fillOpacity: 1,
        color: '#fff',
        weight: 2,
        fillColor: '#135bd5',
        interactive: false,
      }).addTo(g),
    )
    return () => {
      g.remove()
    }
  }, [points, measure, map, polygon])
  useEffect(() => {
    const close = () => setFull(!!document.fullscreenElement)
    document.addEventListener('fullscreenchange', close)
    return () => document.removeEventListener('fullscreenchange', close)
  }, [])
  const length = points.slice(1).reduce((sum, p, i) => sum + p.distanceTo(points[i]), 0)
  const notice = issue || error || baseErr
  function cambiarFoto(visible: boolean, destino?: 'centro' | 'cobertura') {
    if (!ortofoto) return
    cambiarCapa({ ...ortofoto, visible })
    setBase('Calles')
    if (!visible || !map) return
    if (destino === 'cobertura') {
      const area = areaVisible(map)
      map.fitBounds(cobertura, {
        paddingTopLeft: area.getTopLeft().add([10, 10]),
        paddingBottomRight: map.getSize().subtract(area.getBottomRight()).add([10, 10]),
        animate: false,
      })
      report('')
    } else if (destino === 'centro') {
      centrar(map, centroMinas(map), 18)
      report('')
    }
  }
  return (
    <section
      className={
        'atlas' +
        (measure ? ' measuring' : '') +
        (full ? ' full' : '') +
        (ide && zoom < 18 ? ' sitios-compactos' : '')
      }
      aria-label="Mapa interactivo"
    >
      <div
        className={'map ' + (base === 'Gris' ? 'mono' : '')}
        ref={host}
        data-features={count}
        aria-label="Mapa de Lavalleja"
      />
      <div className="tools float">
        <button
          aria-pressed={measure}
          title="Medir distancia"
          onClick={() => {
            setMeasure(!measure)
            trace([])
            report('')
            areaMode(false)
            setShared(false)
          }}
        >
          <Ruler />
          <span>Medir</span>
        </button>
        <button title="Imprimir mapa" onClick={() => window.print()}>
          <Printer />
          <span>Imprimir</span>
        </button>
        <button
          title="Compartir"
          onClick={() => {
            const p = map?.containerPointToLatLng(areaVisible(map).getCenter())
            const params = detail
              ? enlaceFicha(detail).slice(2)
              : (ide ? 'datos=ide&' : '') +
                'mapa=' +
                [p?.lat.toFixed(6), p?.lng.toFixed(6), zoom].join(',')
            setMeasure(false)
            setLink(location.origin + '/?' + params)
            setShared(!shared)
            setCopied(false)
          }}
        >
          <Share2 />
          <span>Compartir</span>
        </button>
      </div>
      {shared && (
        <section className="floating-panel float">
          <button
            className="icon close"
            aria-label="Cerrar enlace"
            onClick={() => setShared(false)}
          >
            <X />
          </button>
          <b>{detail ? 'Compartir padrón' : 'Compartir mapa'}</b>
          <input readOnly aria-label="Enlace" value={link} onFocus={(e) => e.target.select()} />
          <button
            className="primary"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(link)
                setCopied(true)
              } catch {
                report('Seleccioná el enlace y copialo.')
              }
            }}
          >
            {copied ? <Check /> : <Copy />}
            {copied ? 'Copiado' : 'Copiar enlace'}
          </button>
          {map &&
            zoom >= 15 &&
            layers.some((l) => l.id === parcelario && l.visible && l.zoom_min <= zoom) && (
              <button
                className="secondary"
                onClick={async () => {
                  const capa = layers.find((l) => l.id === parcelario)!
                  try {
                    const features = await elementos(capa, limitesVisibles(map), zoom)
                    if (features.features.length) save('padrones-visibles', features)
                    else report('Sin padrones en esta ventana.')
                  } catch (e) {
                    report(message(e))
                  }
                }}
              >
                Descargar padrones visibles
              </button>
            )}
        </section>
      )}
      <div className="navigation">
        <div className="float">
          <button
            className="icon"
            title="Acercar"
            disabled={zoom >= 20}
            onClick={() => map?.setZoomAround(areaVisible(map).getCenter(), map.getZoom() + 1)}
          >
            <Plus />
          </button>
          <button
            className="icon"
            title="Alejar"
            disabled={zoom <= 8}
            onClick={() => map?.setZoomAround(areaVisible(map).getCenter(), map.getZoom() - 1)}
          >
            <Minus />
          </button>
        </div>
        <div className="float">
          <button
            className="icon"
            title="Vista inicial"
            onClick={() => {
              if (map) centrar(map, ide ? centroMinas(map) : home, ide ? 18 : 15)
              report('')
            }}
          >
            <House />
          </button>
          <button
            className="icon"
            title="Mi ubicación"
            onClick={() =>
              navigator.geolocation?.getCurrentPosition(
                (p) => map && centrar(map, [p.coords.latitude, p.coords.longitude], 17),
                () => report('No pudimos obtener tu ubicación.'),
              )
            }
          >
            <LocateFixed />
          </button>
          <button
            className="icon"
            title="Pantalla completa"
            onClick={async () => {
              if (document.fullscreenElement) await document.exitFullscreen()
              else if (document.fullscreenEnabled)
                await host.current?.parentElement?.requestFullscreen()
              else setFull(!full)
            }}
          >
            {full ? <Minimize /> : <Maximize />}
          </button>
        </div>
      </div>
      {measure && (
        <div className="float measure">
          <select
            aria-label="Tipo de medición"
            value={polygon ? 'area' : 'longitud'}
            onChange={(e) => areaMode(e.target.value === 'area')}
          >
            <option value="longitud">Distancia</option>
            <option value="area">Área</option>
          </select>
          <output>
            {polygon
              ? points.length < 3
                ? 'Marcá tres puntos'
                : '≈ ' + number(surface(points)) + ' m²'
              : points.length < 2
                ? 'Marcá dos puntos'
                : '≈ ' + number(length) + ' m'}
          </output>
          {polygon && points.length >= 3 && (
            <button
              title="Descargar dibujo GeoJSON"
              className="icon"
              onClick={() =>
                save('dibujo', {
                  type: 'Polygon',
                  coordinates: [[...points, points[0]].map((p) => [p.lng, p.lat])],
                })
              }
            >
              <Download />
            </button>
          )}
          <button className="icon" title="Borrar medición" onClick={() => trace([])}>
            <Trash2 />
          </button>
          <button
            className="icon"
            title="Finalizar medición"
            onClick={() => {
              trace([])
              setMeasure(false)
            }}
          >
            <X />
          </button>
        </div>
      )}
      {notice && (
        <div role="status" className="float notice">
          {notice}
          <button
            className="icon"
            title="Cerrar aviso"
            onClick={() => {
              report('')
              setError('')
              baseError('')
            }}
          >
            <X />
          </button>
        </div>
      )}
      <div className="basemap">
        {basePicker && (
          <div className="float choices">
            {[...(ortofoto ? ['Foto aérea'] : []), 'Calles', 'Gris', 'Sin fondo'].map((s) => (
              <button
                type="button"
                key={s}
                aria-pressed={(foto ? 'Foto aérea' : base) === s}
                onClick={() => {
                  if (ortofoto) cambiarFoto(s === 'Foto aérea')
                  if (s !== 'Foto aérea') setBase(s)
                  showBase(false)
                }}
              >
                {(foto ? 'Foto aérea' : base) === s && <Check />}
                {s}
              </button>
            ))}
          </div>
        )}
        <button
          className="float base"
          onClick={() => showBase(!basePicker)}
          aria-expanded={basePicker}
        >
          <span className="sample">
            <Layers />
          </span>
          Mapa base
        </button>
      </div>
      {ortofoto && (
        <PanelIDE
          ortofoto={ortofoto}
          ide={ide}
          fueraDeCobertura={!!map && !cobertura.intersects(limitesVisibles(map))}
          capas={layers}
          zoom={zoom}
          cambiarCapa={cambiarCapa}
          cambiarFoto={cambiarFoto}
          alAbrir={() => {
            setShared(false)
            showBase(false)
          }}
        />
      )}
      <div className="map-credits">
        {(ide || foto) && (
          <a href={proyecto} target="_blank" rel="noreferrer">
            IDL · IDE Uruguay · DNC
          </a>
        )}
        <span>
          {coord.lat.toFixed(5)}, {coord.lng.toFixed(5)}
        </span>
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
          © OpenStreetMap
        </a>
      </div>
    </section>
  )
}
