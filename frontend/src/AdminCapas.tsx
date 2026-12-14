import { useId, useState, type FormEvent } from 'react'
import { api, date, message, prefix, useData, type Layer } from './api'
interface Preview {
  valida: boolean
  version?: number | null
  total: number
  extension: number[] | null
  duplicados?: number
  invalidas?: number
  referencias_rotas?: number
  altas?: number
  bajas?: number
  cambios?: number
  errores?: string[]
  repetida?: boolean
  zoom_min?: number
  zoom_max?: number
}
interface AdminLayer extends Omit<Layer, 'version' | 'fecha'> {
  version: number | null
  fecha: string | null
  habilitada: boolean
  versiones: {
    id: number
    total: number
    fuente: string
    fecha: string
    publicada: boolean
    informe: Preview
  }[]
}
function NewLayer({ created }: { created: (id: string) => void }) {
  const field = useId()
  const [error, warn] = useState('')
  const [busy, wait] = useState(false)
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    warn('')
    wait(true)
    try {
      const { id } = await api<{ id: string }>('/admin/capas', 'POST', {
        id: 'tema-' + form.get('codigo'),
        nombre: form.get('nombre'),
        motivo: form.get('motivo'),
      })
      created(id)
    } catch (err) {
      warn(message(err))
    } finally {
      wait(false)
    }
  }
  return (
    <details>
      <summary id={field + '-title'}>Nueva capa temática</summary>
      <form
        className="g-stack"
        method="post"
        action={prefix + '/admin/capas'}
        aria-labelledby={field + '-title'}
        onSubmit={submit}
      >
        <p>
          Completá los tres campos. La capa queda disponible para importar polígonos y se incorpora
          al mapa al publicar una versión.
        </p>
        <label htmlFor={field + '-nombre'}>
          Nombre público
          <input id={field + '-nombre'} name="nombre" required maxLength={120} />
        </label>
        <label htmlFor={field + '-codigo'}>
          Código permanente
          <small id={field + '-hint'}>
            Usá minúsculas sin tildes, números y guiones, por ejemplo espacios-verdes. Se agrega el
            prefijo tema-.
          </small>
          <input
            id={field + '-codigo'}
            aria-describedby={field + '-hint'}
            name="codigo"
            required
            maxLength={43}
            pattern="[a-z0-9]+(-[a-z0-9]+)*"
            autoCorrect="off"
            autoCapitalize="none"
            spellCheck={false}
          />
        </label>
        <label htmlFor={field + '-motivo'}>
          Motivo del alta
          <input id={field + '-motivo'} name="motivo" required maxLength={500} />
        </label>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button className="primary" type="submit" disabled={busy}>
          {busy ? 'Creando…' : 'Crear capa'}
        </button>
      </form>
    </details>
  )
}
function Review({ data }: { data: Preview }) {
  if (data.zoom_min !== undefined)
    return (
      <p>
        {data.total} teselas · Zoom {data.zoom_min} a {data.zoom_max}
      </p>
    )
  return (
    <section className="g-stack">
      <strong>{data.valida ? 'Validación correcta' : 'El lote tiene errores'}</strong>
      <p>
        {data.total} elementos · {data.altas || 0} altas · {data.bajas || 0} bajas ·{' '}
        {data.cambios || 0} cambios
      </p>
      <p>
        {data.duplicados || 0} duplicados · {data.invalidas || 0} geometrías inválidas ·{' '}
        {data.referencias_rotas || 0} referencias rotas
      </p>
      <small>Extensión · {data.extension?.join(', ') || 'Sin datos'}</small>
      {data.errores?.map((s, i) => (
        <div className="error" key={i}>
          {s}
        </div>
      ))}
    </section>
  )
}
function LayerForm({ l, reload }: { l: AdminLayer; reload: () => void }) {
  const formId = useId()
  const [error, warn] = useState(''),
    [info, notify] = useState(''),
    [busy, wait] = useState(false)
  const [preview, review] = useState<Preview>()
  async function send(e: FormEvent<HTMLFormElement>, action: string) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const path = '/admin/capas/' + l.id
    warn('')
    notify('')
    wait(true)
    try {
      if (action === 'preview') {
        review(undefined)
        const result = await api<Preview>(path + '/importar', 'POST', form)
        review(result)
        if (result.valida)
          notify(
            result.repetida
              ? 'Este lote ya se cargó. Se conserva la versión ' + result.version + '.'
              : 'Versión preparada. Revisá las diferencias antes de publicarla.',
          )
      } else {
        const motivo = form.get('motivo')
        if (action === 'style')
          await api(path, 'PATCH', {
            motivo,
            nombre: form.get('nombre'),
            color: form.get('color'),
            opacidad: Number(form.get('opacidad')),
            zoom_min: Number(form.get('zoom_min')),
            orden: Number(form.get('orden')),
            visible: form.has('visible'),
            habilitada: form.has('habilitada'),
          })
        else await api(path + '/publicar', 'POST', { motivo, version: Number(form.get('version')) })
        reload()
      }
    } catch (e) {
      warn(message(e))
    } finally {
      wait(false)
    }
  }
  return (
    <div className="g-stack">
      <h2 id={formId + '-style'}>{l.nombre}</h2>
      <small>
        {l.id} · {l.version ? 'Versión activa ' + l.version : 'Sin publicación'}
        {!l.habilitada ? ' · Acceso público deshabilitado' : ''}
      </small>
      <form
        className="g-stack"
        method="post"
        aria-labelledby={formId + '-style'}
        onSubmit={(e) => send(e, 'style')}
      >
        <label>
          Nombre
          <input name="nombre" defaultValue={l.nombre} required maxLength={120} />
        </label>
        <div className="row">
          <label>
            Color <input name="color" type="color" defaultValue={l.color} />
          </label>
          <label>
            Orden
            <input type="number" name="orden" min={0} max={1000} defaultValue={l.orden} required />
          </label>
          <label>
            Zoom mínimo
            <input
              type="number"
              name="zoom_min"
              min={0}
              max={22}
              defaultValue={l.zoom_min}
              required
            />
          </label>
          <label>
            Opacidad
            <input
              type="number"
              name="opacidad"
              min={0}
              max={1}
              step={0.01}
              defaultValue={l.opacidad}
              required
            />
          </label>
        </div>
        <div className="row">
          <label>
            <input type="checkbox" name="visible" defaultChecked={l.visible} /> Visible por defecto
          </label>
          <label>
            <input type="checkbox" name="habilitada" defaultChecked={l.habilitada} /> Habilitada
          </label>
        </div>
        <label>
          Motivo del cambio
          <input name="motivo" required maxLength={500} />
        </label>
        <button disabled={busy} className="secondary">
          Guardar estilo
        </button>
      </form>
      {l.tipo === 'vector' && (
        <>
          <h3 id={formId + '-preview'}>Importar versión</h3>
          <form
            className="g-stack"
            method="post"
            action={prefix + '/admin/capas/' + l.id + '/importar'}
            aria-labelledby={formId + '-preview'}
            onSubmit={(e) => send(e, 'preview')}
          >
            <p>
              Subí la capa completa, sin datos personales. Al publicar se retiran los elementos
              ausentes del archivo.
            </p>
            <label>
              GeoJSON, GPKG, SHP en ZIP, CSV con WKT, KML o KMZ
              <input
                type="file"
                name="archivo"
                accept=".geojson,.json,.gpkg,.zip,.csv,.kml,.kmz"
                required
              />
            </label>
            <label>
              Fuente
              <input name="fuente" required maxLength={240} />
            </label>
            <small id={formId + '-srid'}>
              Indicá el código EPSG si el archivo no lo declara. Para KML o KMZ se usa 4326.
            </small>
            <div className="row">
              <label>
                SRID
                <input
                  name="srid"
                  type="number"
                  min={1}
                  max={999999}
                  aria-describedby={formId + '-srid'}
                  placeholder="EPSG de origen"
                />
              </label>
              <label>
                Desde
                <input type="date" name="fecha" required />
              </label>
              <label>
                Hasta
                <input type="date" name="hasta" />
              </label>
            </div>
            <button className="primary" disabled={busy}>
              Previsualizar
            </button>
          </form>
        </>
      )}
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
      {info && <p role="status">{info}</p>}
      {preview && <Review data={preview} />}
      <h3 id={formId + '-publish'}>Publicación y reversión</h3>
      <form
        className="g-stack"
        key={preview?.version}
        method="post"
        action={prefix + '/admin/capas/' + l.id + '/publicar'}
        aria-labelledby={formId + '-publish'}
        onSubmit={(e) => send(e, 'publish')}
      >
        <label>
          Versión
          <select
            name="version"
            defaultValue={preview?.version === l.version ? '' : preview?.version || ''}
            required
          >
            <option value="" disabled>
              Elegí una versión
            </option>
            {preview?.valida &&
              preview.version != null &&
              !l.versiones.some((v) => v.id === preview.version) && (
                <option value={preview.version}>v{preview.version} · Nueva</option>
              )}
            {l.versiones.map((v) => (
              <option key={v.id} value={v.id} disabled={v.publicada}>
                v{v.id} · {v.fuente} · {date(v.fecha)} {v.publicada ? ' · Activa' : ''}
              </option>
            ))}
          </select>
        </label>
        <label>
          Motivo de la publicación
          <input name="motivo" required maxLength={500} />
        </label>
        <button className="primary" disabled={busy}>
          Publicar versión
        </button>
      </form>
      {l.versiones.map((v) => (
        <details key={v.id}>
          <summary>
            v{v.id} · {date(v.fecha)} · {v.total} elementos {v.publicada ? ' · Activa' : ''}
          </summary>
          <Review data={v.informe} />
        </details>
      ))}
    </div>
  )
}
export function AdminCapas() {
  const [revision, refresh] = useState(0)
  const [id, set] = useState('')
  const { data, error } = useData<{ items: AdminLayer[]; puede_crear: boolean }>(
    '/admin/capas',
    revision,
  )
  const layer = data?.items.find((l) => l.id === id) || data?.items[0]
  return (
    <div className="g-paper g-stack">
      <h1>Cartografía y normativa</h1>
      {error && <p className="error">{error}</p>}
      {revision > 0 && data && <p role="status">Cambios guardados.</p>}
      {data?.puede_crear && (
        <NewLayer
          key={revision}
          created={(nuevo) => {
            set(nuevo)
            refresh(revision + 1)
          }}
        />
      )}
      {layer ? (
        <>
          <label>
            Capa
            <select value={layer.id} onChange={(e) => set(e.target.value)}>
              {data?.items.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.nombre}
                </option>
              ))}
            </select>
          </label>
          <LayerForm
            key={layer.id + '-' + revision}
            l={layer}
            reload={() => refresh(revision + 1)}
          />
        </>
      ) : (
        <p>{data ? 'Sin capas disponibles para tu perfil' : 'Cargando…'}</p>
      )}
    </div>
  )
}
