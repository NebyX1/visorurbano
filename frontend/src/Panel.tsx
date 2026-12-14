import { useState } from 'react'
import { Switch } from '@fluentui/react-components'
import {
  ArrowLeft,
  ChevronRight,
  ChevronDown,
  Layers3,
  Search,
  FileDown,
  Landmark,
  MapPin,
  Map,
  Share2,
  Grid2x2,
  Hash,
  SquareDashed,
  Building2,
  MapPinned,
  TriangleAlert,
  X,
  Info,
  MousePointer2,
  Camera,
} from 'lucide-react'
import { DetalleMinas, enlaceFicha } from './Minas'
import { date, number, prefix, type Detail, type Layer, type Results } from './api'

const symbols: Record<string, typeof Map> = {
  'ide-minas': Grid2x2,
  'ide-sitios': MapPin,
  'ide-puertas': Hash,
  'ide-suelo': Map,
  'ide-vuelo': Camera,
  zonas: Map,
  padrones: Grid2x2,
  manzanas: Building2,
  limites: SquareDashed,
  localidades: MapPinned,
}
export function LayerPicker({
  layers,
  change,
  zoom,
}: {
  layers: Layer[]
  change: (l: Layer) => void
  zoom: number
}) {
  const [open, set] = useState('')
  return (
    <div className="layerbox">
      <div className="heading">
        <Layers3 />
        <h2>Capas del mapa</h2>
      </div>
      {layers.length === 0 && <p>No hay capas publicadas.</p>}
      {layers.toReversed().map((l) => {
        const Icon = symbols[l.id] || Map
        return (
          <div key={l.id} className="layer">
            <div className="layer-main">
              <button aria-expanded={l.id === open} onClick={() => set(l.id === open ? '' : l.id)}>
                <span className={'symbol ' + l.id}>
                  <Icon />
                </span>
                <span>
                  {l.nombre}
                  {zoom < l.zoom_min && l.visible && <small>Acercá el mapa</small>}
                </span>
                <ChevronDown className="chevron" />
              </button>
              <Switch
                aria-label={l.nombre}
                checked={l.visible}
                onChange={(_, data) => change({ ...l, visible: data.checked })}
              />
            </div>
            {l.id === open && (
              <section className="layer-details">
                <div>
                  <span className="swatch" style={{ backgroundColor: l.color }} />
                  {l.leyenda} · v{l.version}
                </div>
                <label>
                  Opacidad {Math.round(l.opacidad * 100)} %
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={l.opacidad}
                    onChange={(e) => change({ ...l, opacidad: Number(e.target.value) })}
                  />
                </label>
                <small>
                  {l.atribucion} · {date(l.fecha)} · Zoom mínimo {l.zoom_min}
                </small>
                {!l.vigente && <p className="error">Fuente fuera de vigencia</p>}
              </section>
            )}
          </div>
        )
      })}
    </div>
  )
}
export type Query = {
  q: string
  localidad: string
  por: string
  pagina: number
}
export function SearchForm({
  locales,
  initial,
  search,
  demo,
}: {
  locales: string[]
  initial: Query
  search: (q: Query) => void
  demo: boolean
}) {
  const [mode, setMode] = useState(initial.por)
  const [q, setQ] = useState(initial.q)
  const address = mode === 'direccion'
  return (
    <form
      className="lookup"
      onSubmit={(e) => {
        e.preventDefault()
        const input = new FormData(e.currentTarget)
        search({
          q: q.trim(),
          localidad: String(input.get('localidad')),
          por: mode,
          pagina: 1,
        })
      }}
    >
      <div className="heading">
        <Search />
        <h1>Buscar un padrón</h1>
      </div>
      <div className="segmented">
        <button
          type="button"
          aria-pressed={!address}
          onClick={() => {
            setMode('padron')
            setQ('')
          }}
        >
          Por padrón
        </button>
        <button
          type="button"
          aria-pressed={address}
          onClick={() => {
            setMode('direccion')
            setQ('')
          }}
        >
          Por dirección
        </button>
      </div>
      <label>
        Localidad
        <div className="field">
          <MapPin />
          <select name="localidad" defaultValue={initial.localidad}>
            <option value="">Todas las localidades</option>
            {locales.map((l) => (
              <option key={l}>{l}</option>
            ))}
          </select>
          <ChevronDown />
        </div>
      </label>
      <label>
        {address ? 'Calle y número' : 'Número de padrón'}
        <input
          type="search"
          maxLength={120}
          inputMode={address ? 'text' : 'numeric'}
          placeholder={address ? 'Ej. Treinta y Tres 500' : demo ? 'Ej. 1234' : 'Ingresá el número'}
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </label>
      <button className="primary wide">
        <Search />
        Buscar
      </button>
    </form>
  )
}
export function Matches({
  data,
  choose,
  close,
  page,
}: {
  data: Results
  choose: (id: number) => void
  close: () => void
  page: (num: number) => void
}) {
  return (
    <section className="matches">
      <div className="row">
        <h2 aria-live="polite">{data.total === 1 ? '1 resultado' : data.total + ' resultados'}</h2>
        <button className="icon push" aria-label="Limpiar resultados" onClick={close}>
          <X />
        </button>
      </div>
      {data.total === 0 && (
        <p>Sin coincidencias. Revisá la localidad o buscá por otra dirección.</p>
      )}
      {data.items.map((d) => (
        <button className="match" key={d.id} onClick={() => choose(d.id)}>
          <MapPin />
          <span>
            <b>
              Padrón {d.numero} · {d.localidad}
            </b>
            <small>
              {d.direccion || d.referencia} · {d.zona}
            </small>
            {d.unidad && <small>Unidad {d.unidad}</small>}
          </span>
          <ChevronRight className="push" />
        </button>
      ))}
      {data.total > data.limite && (
        <div className="row">
          <button
            className="secondary"
            disabled={data.pagina === 1}
            onClick={() => page(data.pagina - 1)}
          >
            Anterior
          </button>
          {data.pagina} de {Math.ceil(data.total / data.limite)}
          <button
            className="secondary"
            disabled={data.pagina * data.limite >= data.total}
            onClick={() => page(data.pagina + 1)}
          >
            Siguiente
          </button>
        </div>
      )}
    </section>
  )
}

export function Ficha({
  d,
  start,
  back,
  activity,
}: {
  d: Detail
  start: () => void
  back: () => void
  activity: (s: string) => void
}) {
  const [copy, copied] = useState('')
  const url = location.origin + enlaceFicha(d)
  const origen = d.minas ? '?datos=ide' : ''
  const recurso = prefix + '/padrones/' + d.id
  return (
    <article className="ficha">
      <button className="back link" onClick={back}>
        <ArrowLeft />
        Volver a la búsqueda
      </button>
      <div className="row">
        <h1>Padrón {d.numero}</h1>
        <button
          className="icon push"
          title="Copiar enlace"
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(url)
              copied('Enlace copiado')
            } catch {
              copied(url)
            }
          }}
        >
          <Share2 />
        </button>
      </div>
      {copy && <small role="status">{copy}</small>}
      <p className="row">
        <MapPin />
        {d.direccion || 'Sin dirección'} · {d.localidad}
      </p>
      {d.minas?.sitios.map((s) => (
        <p className="sitio-minas" key={s}>
          <Landmark />
          {s}
        </p>
      ))}
      <dl>
        {Object.entries({
          Zona: d.zona || 'Sin datos',
          'Sección catastral': d.seccion || 'Sin datos',
          Referencia: d.referencia || 'Sin datos',
          Unidad: d.unidad || '—',
          ...(d.minas && {
            'Manzana catastral': d.minas.manzana || 'Sin datos',
            'Régimen catastral': d.minas.regimen || 'Sin datos',
            'Categoría de suelo': d.minas.categoria || 'Sin datos',
          }),
          'Superficie calculada': number(d.superficie_m2) + ' m²',
          'Superficie oficial':
            d.superficie_oficial_m2 == null ? 'Sin datos' : number(d.superficie_oficial_m2) + ' m²',
        }).map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      <small>
        {d.fuente} · v{d.version} · {date(d.fecha)}
      </small>
      {!d.vigente && <p className="error">Fuente fuera de vigencia</p>}
      {d.minas && <small className="ensayo-minas">Trámite de prueba sin validez oficial.</small>}
      <button type="button" className="primary wide" onClick={start}>
        Iniciar trámite
        <ChevronRight />
      </button>
      <a className="secondary wide" href={recurso + '/ficha.pdf' + origen} download>
        <FileDown />
        Descargar ficha PDF
      </a>
      <a
        className="secondary wide"
        href={recurso + '/geometria' + origen}
        download={(d.minas ? 'minas-' + d.numero : 'padron-' + d.id) + '.geojson'}
      >
        Descargar geometría GeoJSON
      </a>
      <div className="heading">
        <Landmark />
        <h2>Normativa</h2>
      </div>
      <div className={'status ' + (d.revision ? 'warn' : '')}>
        <Info />
        {d.estado_normativa}
      </div>
      {d.normativa.length > 0 && (
        <>
          <p>Superficie afectada sin duplicar · {number(d.area_afectada_m2)} m²</p>
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault()
              activity(String(new FormData(e.currentTarget).get('actividad')))
            }}
          >
            <input
              name="actividad"
              aria-label="Actividad"
              placeholder="Consultar actividad"
              maxLength={100}
            />
            <button className="secondary icon" title="Consultar actividad">
              <Search />
            </button>
          </form>
        </>
      )}
      {d.normativa.map((n, i) => (
        <section key={i} className="rule">
          <strong>{n.nombre}</strong>
          <p>
            {n.articulo} · {n.borde ? 'Contacto de borde' : number(n.area_m2) + ' m²'}
            {!n.vigente && ' · Sin vigencia'}
          </p>
          {n.actividad && <p>Actividad · {n.actividad}</p>}
          {n.excepcion && <p>{n.excepcion}</p>}
          {Object.entries(n.parametros).map(([k, v]) => (
            <div key={k}>
              {k} · {String(v)}
            </div>
          ))}
          <small>
            {n.fuente} · v{n.version} · {date(n.fecha)}
          </small>
          {n.documento && n.documento.startsWith('https://') && (
            <a href={n.documento} rel="noreferrer" target="_blank">
              Ver documento
            </a>
          )}
        </section>
      ))}
      {d.minas && <DetalleMinas d={d} />}
    </article>
  )
}
export function Trial() {
  return (
    <div className="trial">
      <TriangleAlert />
      Datos de prueba
    </div>
  )
}
export function Hint() {
  return (
    <div className="hint">
      <MousePointer2 />
      También podés seleccionar un padrón en el mapa.
    </div>
  )
}
