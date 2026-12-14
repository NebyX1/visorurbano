import { useRef, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  Bell,
  Building2,
  ChartColumn,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  Download,
  FilePlus2,
  FileText,
  FolderOpen,
  Inbox,
  Layers,
  MapPinned,
  Paperclip,
  Save,
  Search,
  ShieldCheck,
  UserRound,
  Users,
} from 'lucide-react'
import { api, date, prefix, useData, type User, type Detail } from './api'
import { Areas, Auditoria, Catalogo, Perfil, Usuarios } from './GestionAdmin'
import {
  Cargar,
  Formulario,
  hora,
  humanizar,
  normalizar,
  respuesta,
  useOperacion,
  type Area,
  type Respuestas,
  type Tramite,
} from './GestionComun'
import { AdminCapas } from './AdminCapas'
import './gestion.css'

interface Resumen {
  id: number
  numero: string | null
  estado: string
  canal: string
  area: string
  padron_id: number
  padron: string
  localidad: string
  tipo: string
  asignado_id: number | null
  fecha: string
  vence: string | null
  acciones: string[]
}
interface Expediente extends Resumen {
  tramite: Tramite
  respuestas?: Respuestas
  version_padron: number
  titular: string
  detalle: string
  representado: string
  editable: boolean
  historial: {
    fecha: string
    accion: string
    estado: string
    motivo: string
    usuario_id?: number
  }[]
  adjuntos: {
    id: number
    nombre: string
    requisito: string
    version: number
    sha256: string
    fecha: string
  }[]
  documentos: { id: number; tipo: string; codigo: string; sha256: string; fecha: string }[]
  bloqueo: string
  observado: string | null
}
interface Pagina {
  items: Resumen[]
  total: number
  pagina: number
}
interface Aviso {
  id: number
  expediente_id: number
  fecha: string
  mensaje: string
}
interface Informe {
  total: number
  canales: { web: number; ventanilla: number }
  estados: Conteo
  equipo: Conteo
  tipos: Conteo
  localidades: Conteo
  hitos: Conteo
  emitidos_por_localidad: Conteo
  emisiones_mensuales: { mes: string; localidad: string; cantidad: number }[]
}
type Conteo = Record<string, number>
type Destino = (id: number) => void
type Filtro = Record<string, string>

const estados: Record<string, string> = {
  borrador: 'Borrador',
  presentado: 'Presentado',
  recibido: 'Recibido',
  en_revision: 'En revisión',
  observado: 'Observado',
  elevado: 'Elevado',
  aprobado: 'Aprobado',
  rechazado: 'Rechazado',
  emitido: 'Emitido',
  cerrado: 'Cerrado',
  desistido: 'Desistido',
  vencido: 'Vencido',
}
const acciones: Record<string, string> = {
  presentar: 'Presentar',
  recibir: 'Recibir',
  derivar: 'Derivar',
  asignar: 'Asignar',
  revisar: 'Revisar',
  observar: 'Observar',
  subsanar: 'Subsanar',
  elevar: 'Elevar',
  devolver: 'Devolver',
  aprobar: 'Aprobar',
  rechazar: 'Rechazar',
  emitir: 'Emitir',
  cerrar: 'Cerrar',
  desistir: 'Desistir',
  vencer: 'Vencer',
  reabrir: 'Reabrir',
  nota: 'Nota interna',
}
const eventos: Record<string, string> = {
  crear: 'Borrador creado',
  guardar: 'Cambios guardados',
  adjuntar: 'Archivo adjuntado',
  asignar: 'Asignación',
  derivar: 'Derivación',
  nota: 'Nota interna',
  devolver: 'Devuelto a revisión',
  subsanar: 'Corrección presentada',
  reabrir: 'Reabierto',
}
const directas = ['presentar', 'recibir', 'revisar', 'emitir', 'cerrar']
const requiereRevisar = ['aprobar', 'rechazar']
const descarga = (ruta: string) => prefix + ruta

function Estado({ estado }: { estado: string }) {
  return (
    <span className="g-status" data-estado={estado}>
      {estados[estado] ?? humanizar(estado)}
    </span>
  )
}

function Nuevo({ padron, user, abrir }: { padron: Detail; user: User; abrir: Destino }) {
  const { aviso, ocupado, ejecutar } = useOperacion()
  const [seleccion, cambiar] = useState<number>()
  const [presencial, canal] = useState(user.roles.includes('ventanilla'))
  const [respuestas, responder] = useState<Record<number, Respuestas>>({})
  return (
    <div className="g-columns">
      <section className="g-paper g-stack">
        <div className="row">
          <FilePlus2 size={20} />
          <h2>Datos de la solicitud</h2>
        </div>
        {padron.minas && (
          <p className="g-note">
            Padrón {padron.numero} de {padron.localidad} · Trámite de prueba sin validez oficial.
          </p>
        )}
        <Cargar<Tramite[]> ruta="/tramites">
          {(todos) => {
            const tipos = presencial ? todos.filter((t) => t.area === user.area) : todos
            const tram = tipos.find((t) => t.id === seleccion) ?? tipos[0]
            return (
              <form
                className="g-stack"
                method="post"
                action={prefix + '/expedientes'}
                aria-label={`Solicitud para el padrón ${padron.numero}`}
                onSubmit={(e) => {
                  e.preventDefault()
                  const datos = new FormData(e.currentTarget)
                  void ejecutar(async () => {
                    const exp = await api<Expediente>('/expedientes', 'POST', {
                      ...Object.fromEntries(datos),
                      padron_id: padron.id,
                      version_padron: padron.version,
                      tramite_id: tram.id,
                      respuestas: normalizar(tram.campos ?? [], respuestas[tram.id] ?? {}),
                    })
                    abrir(exp.id)
                  })
                }}
              >
                {user.roles.includes('solicitante') && user.roles.includes('ventanilla') && (
                  <label className="g-check">
                    <input
                      type="checkbox"
                      checked={presencial}
                      onChange={(e) => canal(e.target.checked)}
                    />
                    Ingreso por ventanilla
                  </label>
                )}
                {!tram ? (
                  <p>No hay trámites habilitados para este canal.</p>
                ) : (
                  <>
                    <label>
                      Trámite
                      <select
                        name="tramite_id"
                        value={tram.id}
                        onChange={(e) => cambiar(Number(e.target.value))}
                      >
                        {tipos.map((t) => (
                          <option key={t.id} value={t.id}>
                            {t.nombre}
                          </option>
                        ))}
                      </select>
                    </label>
                    <p className="g-muted">
                      {tram.area} · Versión {tram.version}
                      {tram.plazo_dias !== null && ' · ' + tram.plazo_dias + ' días'}
                      {tram.costo_uyu !== null &&
                        ' · ' +
                          tram.costo_uyu.toLocaleString('es-UY', {
                            style: 'currency',
                            currency: 'UYU',
                          })}
                    </p>
                    {!!tram.requisitos.length && (
                      <div>
                        <strong>Documentos a presentar</strong>
                        <ul>
                          {tram.requisitos.map((r) => (
                            <li key={r}>{r}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {presencial && (
                      <label>
                        Correo del solicitante
                        <input
                          type="email"
                          name="titular_email"
                          autoComplete="off"
                          required
                          maxLength={254}
                          placeholder="Correo de la cuenta registrada"
                        />
                      </label>
                    )}
                    <label>
                      Detalle de la solicitud
                      <textarea
                        name="detalle"
                        rows={4}
                        maxLength={5000}
                        placeholder="Describí la consulta o el proyecto para este padrón."
                      />
                    </label>
                    <label>
                      Persona representada (opcional)
                      <input name="representado" maxLength={200} />
                    </label>
                    <Formulario
                      tramite={tram}
                      valores={respuestas[tram.id] ?? {}}
                      ocupado={ocupado}
                      cambiar={(datos) => responder((prev) => ({ ...prev, [tram.id]: datos }))}
                    />
                    <p className="g-muted">
                      Podrás revisar los datos y agregar archivos antes de presentar la solicitud.
                    </p>
                    {aviso}
                    <div>
                      <button className="primary" disabled={ocupado}>
                        Crear borrador <ArrowRight size={17} />
                      </button>
                    </div>
                  </>
                )}
              </form>
            )
          }}
        </Cargar>
      </section>
      <section className="g-paper g-stack">
        <div className="row">
          <MapPinned size={20} />
          <h2>Padrón {padron.numero}</h2>
        </div>
        <div>
          <strong>{padron.localidad}</strong>
          <p>{padron.direccion || 'Sin dirección registrada'}</p>
        </div>
        <p className="g-muted">
          Sección {padron.seccion || 'sin datos'} · {padron.zona}{' '}
          {padron.unidad && '· Unidad ' + padron.unidad}
        </p>
        <div className="g-rule">
          <p>{padron.fuente}</p>
          <p className="g-muted">
            Versión {padron.version} · {date(padron.fecha)}
          </p>
        </div>
        {padron.revision && <p className="g-note">{padron.estado_normativa}</p>}
      </section>
    </div>
  )
}

function Filtros({
  filtros,
  aplicar,
  user,
}: {
  filtros: Filtro
  aplicar: (f: Filtro) => void
  user: User
}) {
  const { data } = useData<Tramite[]>('/tramites')
  const mas = [
    'tipo',
    'area',
    'desde',
    'hasta',
    'canal',
    'emitidos',
    'asignado',
    'vencidos',
    'pendientes',
    'localidad',
    'mes_emision',
  ].some((k) => !!filtros[k])
  return (
    <form
      className="g-stack g-filter"
      onSubmit={(e) => {
        e.preventDefault()
        const query: Filtro = {}
        for (const [key, value] of new FormData(e.currentTarget)) {
          if (typeof value === 'string' && value.trim()) query[key] = value.trim()
        }
        aplicar(query)
      }}
    >
      <div className="row">
        <label className="g-grow">
          Buscar
          <input
            type="search"
            name="q"
            maxLength={100}
            placeholder="Expediente o padrón"
            defaultValue={filtros.q}
          />
        </label>
        <label>
          Estado
          <select name="estado" defaultValue={filtros.estado}>
            <option value="">Todos los estados</option>
            {Object.entries(estados).map(([id, etiqueta]) => (
              <option key={id} value={id}>
                {etiqueta}
              </option>
            ))}
          </select>
        </label>
        <button className="primary">
          <Search size={16} />
          Buscar
        </button>
        <button type="button" className="secondary" onClick={() => aplicar({})}>
          Limpiar
        </button>
      </div>
      <details open={mas}>
        <summary>Más filtros</summary>
        <div className="g-grid">
          <label>
            Trámite
            {data ? (
              <select name="tipo" defaultValue={filtros.tipo}>
                <option value="">Todos los trámites</option>
                {data.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.nombre}
                  </option>
                ))}
              </select>
            ) : (
              <span>Cargando…</span>
            )}
          </label>
          <label>
            Área
            <input name="area" defaultValue={filtros.area} />
          </label>
          <label>
            Localidad
            <input
              name="localidad"
              defaultValue={filtros.localidad === '__rural__' ? 'Sin localidad' : filtros.localidad}
            />
          </label>
          <label>
            Mes de emisión
            <input type="month" name="mes_emision" defaultValue={filtros.mes_emision} />
          </label>
          <label>
            Canal
            <select name="canal" defaultValue={filtros.canal}>
              <option value="">Todos los canales</option>
              <option value="web">En línea</option>
              <option value="ventanilla">Presencial en ventanilla</option>
            </select>
          </label>
          <label>
            Desde
            <input type="date" name="desde" defaultValue={filtros.desde} />
          </label>
          <label>
            Hasta
            <input type="date" name="hasta" defaultValue={filtros.hasta} />
          </label>
        </div>
        <div className="row">
          {user.roles.includes('revisor') && (
            <label className="g-check">
              <input
                type="checkbox"
                name="asignado"
                value={user.id}
                defaultChecked={!!filtros.asignado}
              />
              Mis asignados
            </label>
          )}
          <label className="g-check">
            <input
              type="checkbox"
              name="pendientes"
              value="1"
              defaultChecked={!!filtros.pendientes}
            />
            Pendientes
          </label>
          <label className="g-check">
            <input type="checkbox" name="vencidos" value="1" defaultChecked={!!filtros.vencidos} />
            Fuera de plazo
          </label>
          <label className="g-check">
            <input
              type="checkbox"
              name="emitidos"
              value="1"
              defaultChecked={filtros.emitidos === '1'}
            />
            Con resultado emitido
          </label>
        </div>
      </details>
    </form>
  )
}

function Bandeja({
  query,
  abrir,
  pagina,
  cambiar,
}: {
  query: string
  abrir: Destino
  pagina: number
  cambiar: (p: number) => void
}) {
  const params = new URLSearchParams(query)
  params.set('pagina', String(pagina))
  return (
    <Cargar<Pagina> ruta={'/expedientes?' + params}>
      {(data) =>
        !data.total ? (
          <div className="g-empty">
            <Inbox size={33} />
            <h2>Sin expedientes</h2>
            <p>Los trámites que coincidan con la búsqueda aparecerán aquí.</p>
          </div>
        ) : (
          <>
            <strong>
              {data.total} {data.total === 1 ? 'expediente' : 'expedientes'}
            </strong>
            <div>
              {data.items.map((e) => (
                <button className="g-item" key={e.id} onClick={() => abrir(e.id)}>
                  <span>
                    <strong>{e.numero || 'Borrador ' + e.id}</strong>
                    <small>
                      {date(e.fecha)} · {e.area}
                    </small>
                    <small>{e.canal === 'web' ? 'En línea' : 'Presencial en ventanilla'}</small>
                  </span>
                  <span>
                    {e.tipo}
                    <small>
                      Padrón {e.padron} · {e.localidad}
                    </small>
                  </span>
                  <span>
                    <Estado estado={e.estado} />
                    {e.vence && <small>Vence el {date(e.vence)}</small>}
                  </span>
                  <ChevronRight size={18} />
                </button>
              ))}
            </div>
            {data.total > 20 && (
              <div className="row g-between">
                <button
                  className="secondary"
                  disabled={pagina === 1}
                  onClick={() => cambiar(pagina - 1)}
                >
                  <ChevronLeft size={17} />
                  Anterior
                </button>
                <span>
                  {pagina} / {Math.ceil(data.total / 20)}
                </span>
                <button
                  className="secondary"
                  disabled={pagina * 20 >= data.total}
                  onClick={() => cambiar(pagina + 1)}
                >
                  Siguiente
                  <ChevronRight size={17} />
                </button>
              </div>
            )}
          </>
        )
      }
    </Cargar>
  )
}

function Conteos({ titulo, datos }: { titulo: string; datos: Conteo }) {
  return (
    <section className="g-stats">
      <h3>{titulo}</h3>
      {Object.keys(datos).length ? (
        Object.entries(datos).map(([nombre, cantidad]) => (
          <div key={nombre} className="row g-between">
            <span>{estados[nombre] ?? humanizar(nombre)}</span>
            <strong>{cantidad}</strong>
          </div>
        ))
      ) : (
        <p className="g-muted">Sin registros</p>
      )}
    </section>
  )
}
function Reportes({
  query,
  ver,
}: {
  query: string
  ver: (mes: string, localidad: string) => void
}) {
  const { data } = useData<{ id: number; nombre: string }[]>('/equipos')
  return (
    <Cargar<Informe> ruta={'/reportes?' + query}>
      {(r) => (
        <>
          <div className="row g-between">
            <h2>
              {r.total} {r.total === 1 ? 'expediente' : 'expedientes'}
            </h2>
            <div className="row">
              {r.total > 5000 ? (
                <p>Acotá los filtros a 5000 expedientes para exportar.</p>
              ) : (
                ['csv', 'xlsx'].map((formato) => (
                  <a
                    key={formato}
                    className="secondary"
                    href={descarga('/reportes.' + formato + '?' + query)}
                  >
                    <Download size={16} />
                    {formato.toUpperCase()}
                  </a>
                ))
              )}
            </div>
          </div>
          <div className="g-grid">
            <Conteos titulo="Estado actual" datos={r.estados} />
            <Conteos
              titulo="Canal de ingreso"
              datos={{
                'En línea': r.canales.web,
                'Presencial en ventanilla': r.canales.ventanilla,
              }}
            />
            <Conteos titulo="Trámites" datos={r.tipos} />
            <Conteos
              titulo="Responsables"
              datos={Object.fromEntries(
                Object.entries(r.equipo).map(([id, n]) => {
                  const nombre = data?.find((u) => u.id === Number(id))?.nombre
                  return [nombre ? nombre + ' · ' + id : id, n]
                }),
              )}
            />
            <Conteos titulo="Localidades" datos={r.localidades} />
            <Conteos titulo="Hitos del trámite" datos={r.hitos} />
            <Conteos titulo="Resultados emitidos" datos={r.emitidos_por_localidad} />
          </div>
          <section className="g-stack">
            <h3>Emisiones por mes y localidad</h3>
            {r.emisiones_mensuales.length ? (
              r.emisiones_mensuales.map((e) => (
                <button
                  key={e.mes + '-' + e.localidad}
                  className="g-entry g-link"
                  onClick={() => ver(e.mes, e.localidad)}
                >
                  <span>
                    {e.mes} · {e.localidad || 'Sin localidad'}
                  </span>
                  <span className="row">
                    {e.cantidad} {e.cantidad === 1 ? 'resultado' : 'resultados'}{' '}
                    <ChevronRight size={16} />
                  </span>
                </button>
              ))
            ) : (
              <p>Sin emisiones en la selección.</p>
            )}
          </section>
        </>
      )}
    </Cargar>
  )
}

function Acciones({
  exp,
  cambiar,
  ocupado,
  enviar,
  alerta,
}: {
  exp: Expediente
  cambiar: () => void
  ocupado: boolean
  enviar: (a: string, datos: Record<string, unknown>) => void
  alerta: string
}) {
  const [accion, elegir] = useState('')
  const [motivo, escribir] = useState('')
  const cambio = alerta.includes('normativa cambiaron')
  if (!exp.acciones.length) return exp.bloqueo ? <p className="g-note">{exp.bloqueo}</p> : null
  return (
    <section className="g-paper g-stack">
      <h2>{accion ? acciones[accion] : 'Acciones disponibles'}</h2>
      {exp.bloqueo && <p className="g-note">{exp.bloqueo}</p>}
      {!accion ? (
        <div className="row">
          {exp.acciones.map((a) => (
            <button
              key={a}
              disabled={ocupado}
              className={
                ['desistir', 'rechazar', 'vencer'].includes(a)
                  ? 'secondary g-danger'
                  : directas.includes(a) || a === 'subsanar'
                    ? 'primary'
                    : 'secondary'
              }
              onClick={() => {
                cambiar()
                if (directas.includes(a)) enviar(a, {})
                else elegir(a)
              }}
            >
              {acciones[a] ?? humanizar(a)}
            </button>
          ))}
        </div>
      ) : (
        <form
          className="g-stack"
          onSubmit={(e) => {
            e.preventDefault()
            const form = new FormData(e.currentTarget)
            enviar(accion, {
              ...Object.fromEntries(form),
              asignado_id: form.get('asignado_id') ? Number(form.get('asignado_id')) : undefined,
              aceptar_cambios: form.has('aceptar_cambios'),
            })
          }}
        >
          {accion === 'derivar' && (
            <Cargar<Area[]> ruta="/areas">
              {(areas) => (
                <label>
                  Área de destino
                  <select name="area" required>
                    <option value="">Seleccioná un área</option>
                    {areas
                      .filter((a) => a.activa && a.nombre !== exp.area)
                      .map((a) => (
                        <option key={a.nombre}>{a.nombre}</option>
                      ))}
                  </select>
                </label>
              )}
            </Cargar>
          )}
          {accion === 'asignar' && (
            <Cargar<{ id: number; nombre: string; area: string }[]> ruta="/equipos">
              {(usuarios) => (
                <label>
                  Revisor
                  <select name="asignado_id" required>
                    <option value="">Seleccioná un revisor</option>
                    {usuarios
                      .filter((u) => u.area === exp.area)
                      .map((u) => (
                        <option key={u.id} value={u.id}>
                          {u.nombre}
                        </option>
                      ))}
                  </select>
                </label>
              )}
            </Cargar>
          )}
          {accion === 'observar' && (
            <label>
              Documento a corregir
              <select name="requisito">
                <option value="">Detalle o adjunto</option>
                {[...exp.tramite.requisitos, 'Anexo'].map((r) => (
                  <option key={r}>{r}</option>
                ))}
              </select>
            </label>
          )}
          {accion === 'nota' && (
            <p className="g-note">La nota interna solo será visible para el equipo autorizado.</p>
          )}
          <label>
            Motivo
            <textarea
              name="motivo"
              required
              maxLength={2000}
              rows={4}
              value={motivo}
              onChange={(e) => escribir(e.target.value)}
            />
          </label>
          {requiereRevisar.includes(accion) && cambio && (
            <label className="g-check">
              <input name="aceptar_cambios" required type="checkbox" />
              Revisé la ficha vigente y sus cambios.
            </label>
          )}
          <div className="row">
            <button className="primary" disabled={ocupado}>
              Confirmar
            </button>
            <button
              type="button"
              className="secondary"
              disabled={ocupado}
              onClick={() => {
                cambiar()
                elegir('')
                escribir('')
              }}
            >
              Cancelar
            </button>
          </div>
        </form>
      )}
    </section>
  )
}

function VistaExpediente({ inicial, volver }: { inicial: Expediente; volver: () => void }) {
  const [exp, actualizar] = useState(inicial)
  const [detalle, escribir] = useState(exp.detalle)
  const [representado, representar] = useState(exp.representado)
  const [respuestas, responder] = useState<Respuestas>(exp.respuestas ?? {})
  const { aviso, ocupado, ejecutar, limpiar, error } = useOperacion()
  const [estado, siguiente] = useState(0)
  const ruta = '/expedientes/' + exp.id
  const campos = exp.tramite.campos ?? []
  const modificado =
    detalle !== exp.detalle ||
    representado !== exp.representado ||
    campos.some((c) => respuesta(exp.respuestas ?? {}, c.clave) !== respuesta(respuestas, c.clave))
  async function guardar() {
    if (!modificado || !exp.editable) return
    const d = await api<Expediente>(ruta, 'PATCH', {
      detalle,
      representado,
      respuestas: normalizar(campos, respuestas),
    })
    actualizar(d)
    escribir(d.detalle)
    representar(d.representado)
    responder(d.respuestas ?? {})
  }
  function enviar(accion: string, datos: Record<string, unknown>) {
    void ejecutar(async () => {
      if (['presentar', 'subsanar'].includes(accion)) {
        await guardar()
        const faltan = campos.filter((c) => c.obligatorio && !respuesta(respuestas, c.clave).trim())
        if (faltan.length)
          throw new Error(
            'Antes de continuar, completá ' +
              faltan.map((c) => '«' + c.etiqueta + '»').join(', ') +
              '.',
          )
      }
      const d = await api<Expediente | { derivado: true }>(ruta + '/acciones', 'POST', {
        accion,
        ...datos,
      })
      if ('derivado' in d) {
        volver()
        return
      }
      actualizar(d)
      siguiente((n) => n + 1)
    }, 'Acción registrada.')
  }
  const observacion =
    exp.estado === 'observado'
      ? exp.historial.findLast((ev) => ev.accion === 'observar')
      : undefined
  return (
    <div className="g-stack">
      <div className="g-paper g-stack">
        <div className="row g-between">
          <h2>{exp.numero || 'Borrador ' + exp.id}</h2>
          <Estado estado={exp.estado} />
        </div>
        <h3>
          {exp.tipo} · {exp.area}
        </h3>
        <div className="g-grid">
          <div>
            <small>Solicitante</small>
            {exp.titular}
          </div>
          <div>
            <small>Padrón</small>
            {exp.padron} · {exp.localidad} · v{exp.version_padron}
          </div>
          <div>
            <small>Ingreso</small>
            {date(exp.fecha)} · {exp.canal === 'web' ? 'En línea' : 'Ventanilla'}
          </div>
          {exp.vence && (
            <div>
              <small>Vencimiento</small>
              {date(exp.vence)}
            </div>
          )}
        </div>
        {observacion && (
          <p className="g-note">
            <strong>Corrección solicitada {exp.observado && '· ' + exp.observado}</strong>
            <br />
            {observacion.motivo}
          </p>
        )}
      </div>
      <div className="g-columns">
        <div className="g-stack">
          <section className="g-paper g-stack">
            {exp.editable ? (
              <form
                className="g-stack"
                onSubmit={(e) => {
                  e.preventDefault()
                  void ejecutar(guardar, 'Cambios guardados.')
                }}
              >
                <label>
                  Detalle de la solicitud
                  <textarea
                    rows={4}
                    disabled={ocupado}
                    maxLength={5000}
                    value={detalle}
                    onChange={(e) => escribir(e.target.value)}
                  />
                </label>
                <label>
                  Persona representada (opcional)
                  <input
                    maxLength={200}
                    disabled={ocupado}
                    value={representado}
                    onChange={(e) => representar(e.target.value)}
                  />
                </label>
                <Formulario
                  tramite={exp.tramite}
                  valores={respuestas}
                  cambiar={responder}
                  ocupado={ocupado}
                />
                <div>
                  <button className="secondary" disabled={ocupado || !modificado}>
                    <Save size={16} />
                    Guardar cambios
                  </button>
                </div>
              </form>
            ) : (
              <>
                <h2>Detalle de la solicitud</h2>
                <p className="g-text">{exp.detalle}</p>
                {exp.representado && <p>En representación de {exp.representado}</p>}
                <Formulario tramite={exp.tramite} valores={exp.respuestas ?? {}} />
              </>
            )}
          </section>
          <section className="g-paper g-stack">
            <div className="row">
              <Paperclip size={18} />
              <h2>Adjuntos</h2>
            </div>
            {exp.adjuntos.map((a) => (
              <div key={a.id} className="g-entry">
                <div>
                  <strong>
                    {a.requisito} · v{a.version}
                  </strong>
                  <small>
                    {a.nombre} · {hora(a.fecha)}
                  </small>
                </div>
                <a
                  className="secondary"
                  href={descarga('/adjuntos/' + a.id)}
                  aria-label={'Descargar ' + a.nombre + ' versión ' + a.version}
                >
                  <Download size={16} />
                  Descargar
                </a>
              </div>
            ))}
            {!exp.adjuntos.length && !exp.editable && <p className="g-muted">Sin adjuntos.</p>}
            {exp.editable && (
              <form
                className="g-stack"
                onSubmit={(e) => {
                  e.preventDefault()
                  const form = e.currentTarget
                  const carga = new FormData(form)
                  void ejecutar(async () => {
                    actualizar(await api<Expediente>(ruta + '/adjuntos', 'POST', carga))
                    form.reset()
                  }, 'Archivo guardado.')
                }}
              >
                <label>
                  Requisito
                  <select name="requisito" defaultValue={exp.observado ?? undefined}>
                    {[...exp.tramite.requisitos, 'Anexo'].map((r) => (
                      <option key={r}>{r}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Archivo PDF, JPEG o PNG de hasta 8 MiB
                  <input type="file" name="archivo" required accept=".pdf,.jpeg,.jpg,.png" />
                </label>
                <div>
                  <button className="secondary" disabled={ocupado}>
                    <Paperclip size={16} />
                    Adjuntar
                  </button>
                </div>
              </form>
            )}
          </section>
          {!!exp.documentos.length && (
            <section className="g-paper g-stack">
              <div className="row">
                <FileText size={18} />
                <h2>Documentos emitidos</h2>
              </div>
              {exp.documentos.map((d) => (
                <div className="g-entry" key={d.id}>
                  <div>
                    <strong>{d.tipo}</strong>
                    <small>Código de verificación</small>
                    <code>{d.codigo}</code>
                  </div>
                  <a
                    className="secondary"
                    href={descarga('/documentos/' + d.id)}
                    aria-label={'Descargar ' + d.tipo}
                  >
                    <Download size={16} />
                    PDF
                  </a>
                </div>
              ))}
            </section>
          )}
        </div>
        <div className="g-stack">
          {aviso}
          <Acciones
            key={estado}
            exp={exp}
            cambiar={limpiar}
            ocupado={ocupado}
            enviar={enviar}
            alerta={error}
          />
          <section className="g-paper g-stack">
            <h2>Historial</h2>
            <ol className="g-events">
              {exp.historial.toReversed().map((ev, i) => (
                <li key={i}>
                  <strong>
                    {eventos[ev.accion] ?? estados[ev.estado] ?? humanizar(ev.accion)}
                  </strong>
                  <small>
                    {hora(ev.fecha)}
                    {ev.usuario_id && ' · Usuario ' + ev.usuario_id}
                  </small>
                  {ev.motivo && <p className="g-text">{ev.motivo}</p>}
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>
    </div>
  )
}

export default function Gestion({
  user,
  padron,
  volver,
}: {
  user: User
  padron: Detail | null
  volver: () => void
}) {
  const tiene = (...roles: string[]) => roles.some((r) => user.roles.includes(r))
  const puedeCrear = tiene('solicitante', 'ventanilla')
  const opciones = [
    { titulo: 'Nuevo trámite', icono: FilePlus2, visible: !!padron && puedeCrear },
    { titulo: 'Expedientes', icono: FolderOpen, visible: true },
    { titulo: 'Avisos', icono: Bell, visible: true },
    { titulo: 'Reportes', icono: ChartColumn, visible: tiene('director', 'admin') },
    { titulo: 'Trámites', icono: ClipboardList, visible: tiene('admin') },
    { titulo: 'Usuarios', icono: Users, visible: tiene('admin') },
    { titulo: 'Áreas', icono: Building2, visible: tiene('admin') },
    { titulo: 'Cartografía', icono: Layers, visible: tiene('admin', 'capas', 'normativa') },
    { titulo: 'Auditoría', icono: ShieldCheck, visible: tiene('admin') && user.is_superuser },
    { titulo: 'Mi perfil', icono: UserRound, visible: true },
  ].filter((o) => o.visible)
  const [seccion, navegar] = useState(opciones[0].titulo)
  const [eid, seleccionar] = useState<number>()
  const [filtros, filtrar] = useState<Filtro>({})
  const [pagina, cambiar] = useState(1)
  const [revision, refrescar] = useState(0)
  const contenedor = useRef<HTMLDivElement>(null)
  const titulo = useRef<HTMLHeadingElement>(null)
  function ir(destino: string, id?: number) {
    navegar(destino)
    seleccionar(id)
    refrescar((n) => n + 1)
    if (contenedor.current) contenedor.current.scrollTop = 0
    titulo.current?.focus()
  }
  function abrir(id: number) {
    ir('Expedientes', id)
  }
  const query = new URLSearchParams(filtros).toString()
  return (
    <div className="gestion" ref={contenedor}>
      <div className="g-shell">
        <div className="g-aside">
          <div className="g-account">
            <strong>{user.nombre}</strong>
            <small>
              {user.is_superuser ? 'Superadministrador' : user.roles.map(humanizar).join(' · ')}
              {user.area && ' · ' + user.area}
            </small>
          </div>
          <nav aria-label="Gestión" className="g-nav">
            {opciones.map(({ titulo: opcion, icono: Icon }) => (
              <button
                key={opcion}
                aria-current={seccion === opcion ? 'page' : undefined}
                onClick={() => ir(opcion)}
              >
                <Icon size={18} />
                {opcion}
              </button>
            ))}
          </nav>
          <select
            className="g-menu"
            aria-label="Sección de gestión"
            value={seccion}
            onChange={(e) => ir(e.target.value)}
          >
            {opciones.map((o) => (
              <option key={o.titulo}>{o.titulo}</option>
            ))}
          </select>
          <button className="g-map" onClick={volver}>
            <ArrowLeft size={16} />
            Volver al mapa
          </button>
        </div>
        <div className="g-stack">
          <div className="row g-between">
            <h1 ref={titulo} tabIndex={-1}>
              {eid ? 'Expediente' : seccion}
            </h1>
            {eid ? (
              <button className="secondary" onClick={() => ir('Expedientes')}>
                <ChevronLeft size={16} />
                Volver a la bandeja
              </button>
            ) : (
              seccion === 'Expedientes' &&
              puedeCrear && (
                <button
                  className="primary"
                  onClick={() => (padron ? ir('Nuevo trámite') : volver())}
                >
                  <MapPinned size={17} />
                  {padron ? 'Nuevo trámite' : 'Buscar padrón'}
                </button>
              )
            )}
          </div>
          {seccion === 'Nuevo trámite' && padron && (
            <Nuevo user={user} padron={padron} abrir={abrir} />
          )}
          {eid && (
            <Cargar<Expediente> ruta={'/expedientes/' + eid}>
              {(data) => (
                <VistaExpediente key={eid} inicial={data} volver={() => ir('Expedientes')} />
              )}
            </Cargar>
          )}
          {!eid && (seccion === 'Expedientes' || seccion === 'Reportes') && (
            <div className="g-paper g-stack">
              <Filtros
                key={'filtros-' + revision}
                filtros={filtros}
                user={user}
                aplicar={(f) => {
                  filtrar(f.localidad === 'Sin localidad' ? { ...f, localidad: '__rural__' } : f)
                  cambiar(1)
                  refrescar((n) => n + 1)
                }}
              />
              {seccion === 'Reportes' ? (
                <Reportes
                  key={revision}
                  query={query}
                  ver={(mes, localidad) => {
                    filtrar({ ...filtros, mes_emision: mes, localidad: localidad || '__rural__' })
                    cambiar(1)
                    ir('Expedientes')
                  }}
                />
              ) : (
                <Bandeja
                  key={revision}
                  query={query}
                  abrir={abrir}
                  pagina={pagina}
                  cambiar={cambiar}
                />
              )}
            </div>
          )}
          {seccion === 'Avisos' && (
            <section className="g-paper g-stack">
              <Cargar<Aviso[]> ruta="/notificaciones" revision={revision}>
                {(avisos) =>
                  avisos.length ? (
                    avisos.map((a) => (
                      <button
                        className="g-entry g-link"
                        key={a.id}
                        onClick={() => abrir(a.expediente_id)}
                      >
                        <span>
                          {a.mensaje}
                          <small>{hora(a.fecha)}</small>
                        </span>
                        <ChevronRight size={17} />
                      </button>
                    ))
                  ) : (
                    <p>Tu bandeja de avisos está vacía.</p>
                  )
                }
              </Cargar>
            </section>
          )}
          {seccion === 'Trámites' && <Catalogo />}
          {seccion === 'Áreas' && <Areas />}
          {seccion === 'Usuarios' && <Usuarios user={user} />}
          {seccion === 'Auditoría' && <Auditoria />}
          {seccion === 'Mi perfil' && <Perfil />}
          {seccion === 'Cartografía' && <AdminCapas />}
        </div>
      </div>
    </div>
  )
}
