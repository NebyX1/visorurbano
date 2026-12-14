import { useRef, useState } from 'react'
import { Plus, Save, ShieldCheck, Trash2 } from 'lucide-react'
import { api, useData, type User } from './api'
import {
  Cargar,
  hora,
  humanizar,
  useOperacion,
  valor,
  type Area,
  type Campo,
  type Tramite,
} from './GestionComun'

export function Perfil() {
  const { aviso, ocupado, ejecutar } = useOperacion()
  return (
    <Cargar<User & { segundo_factor: boolean }> ruta="/perfil">
      {(u) => (
        <div className="g-columns">
          <form
            className="g-paper g-stack"
            method="post"
            onSubmit={(e) => {
              e.preventDefault()
              const datos = new FormData(e.currentTarget)
              void ejecutar(async () => {
                if (datos.get('nueva') !== datos.get('confirmar'))
                  throw new Error('La confirmación no coincide con la contraseña nueva.')
                await api('/perfil/contrasena', 'POST', {
                  actual: datos.get('actual'),
                  nueva: datos.get('nueva'),
                  otp: datos.get('otp') ?? '',
                })
                window.location.replace('/')
              })
            }}
          >
            <h2>Cambiar contraseña</h2>
            <label>
              Contraseña actual
              <input
                name="actual"
                type="password"
                required
                autoComplete="current-password"
                maxLength={256}
              />
            </label>
            <label>
              Contraseña nueva
              <input
                name="nueva"
                type="password"
                required
                autoComplete="new-password"
                minLength={12}
                maxLength={256}
              />
            </label>
            <label>
              Confirmar contraseña nueva
              <input
                name="confirmar"
                type="password"
                required
                autoComplete="new-password"
                minLength={12}
                maxLength={256}
              />
            </label>
            {u.segundo_factor && (
              <label>
                Código de doble factor
                <input
                  name="otp"
                  inputMode="numeric"
                  pattern="[0-9]{6}"
                  required
                  maxLength={6}
                  autoComplete="one-time-code"
                />
                <small>Usá un código distinto del que ingresaste al iniciar sesión.</small>
              </label>
            )}
            <p>
              Usá al menos 12 caracteres. Al guardar, se cerrarán todas tus sesiones y volverás al
              mapa.
            </p>
            {aviso}
            <div>
              <button className="primary" disabled={ocupado}>
                Guardar contraseña
              </button>
            </div>
          </form>
          <section className="g-paper g-stack">
            <h2>{u.nombre}</h2>
            <p>{u.email}</p>
            <div>
              <small>Roles</small>
              {u.is_superuser ? 'Superadministrador' : u.roles.map(humanizar).join(', ')}
            </div>
            {u.area && (
              <div>
                <small>Área y localidad</small>
                {u.area} · {u.localidad || 'Todas las localidades'}
              </div>
            )}
            <p>
              Segundo factor{' '}
              {u.segundo_factor
                ? 'por aplicación'
                : u.roles.includes('admin')
                  ? 'por correo'
                  : 'sin configurar'}
            </p>
          </section>
        </div>
      )}
    </Cargar>
  )
}

function AreaSelect({ valor, interna = false }: { valor?: string; interna?: boolean }) {
  const { data, error } = useData<Area[]>('/areas')
  return (
    <label>
      Área
      {error ? (
        <span className="error" role="alert">
          {error}
        </span>
      ) : data ? (
        <select required={!interna} name="area" defaultValue={valor}>
          <option value="">{interna ? 'Sin área' : 'Seleccioná un área'}</option>
          {data
            .filter((a) => a.activa || a.nombre === valor)
            .map((a) => (
              <option key={a.nombre}>{a.nombre}</option>
            ))}
        </select>
      ) : (
        <span role="status">Cargando áreas…</span>
      )}
    </label>
  )
}

function Motivo({ ocupado, texto }: { ocupado: boolean; texto: string }) {
  return (
    <>
      <label>
        Motivo del cambio
        <input name="motivo" maxLength={500} required />
      </label>
      <div>
        <button disabled={ocupado} className="primary">
          <Save size={16} />
          {texto}
        </button>
      </div>
    </>
  )
}

interface FilaCampo {
  id: number
  campo: Campo
}

const tiposCampo: Record<Campo['tipo'], string> = {
  texto: 'Texto',
  numero: 'Número',
  fecha: 'Fecha',
  si_no: 'Sí o no',
}
const lineas = (s: string) =>
  s
    .split('\n')
    .map((v) => v.trim())
    .filter(Boolean)

function EditorCampos({
  filas,
  requisitos,
  cambiar,
  ocupado,
}: {
  filas: FilaCampo[]
  requisitos: string[]
  cambiar: (filas: FilaCampo[]) => void
  ocupado: boolean
}) {
  const proximo = useRef(filas.length)
  const actualizar = (id: number, parte: Partial<Campo>) =>
    cambiar(filas.map((f) => (f.id === id ? { id, campo: { ...f.campo, ...parte } } : f)))
  const agregar = () =>
    cambiar([
      ...filas,
      {
        id: proximo.current++,
        campo: { etiqueta: '', clave: '', tipo: 'texto', obligatorio: false, requisito: '' },
      },
    ])
  return (
    <section className="g-stack g-rule">
      <div className="row g-between">
        <h3>Campos del formulario</h3>
        <span className="g-muted">{filas.length} de 30</span>
      </div>
      <p className="g-muted">
        Usá una clave única que empiece por una letra minúscula y contenga solo letras sin tilde,
        números o guiones bajos. Las claves «constructor» y «prototype» están reservadas. La
        etiqueta es la pregunta que verá la persona.
      </p>
      {filas.map(({ id, campo: c }, i) => {
        const huerfano = c.requisito && !requisitos.includes(c.requisito)
        return (
          <fieldset className="g-stack" key={id} disabled={ocupado}>
            <legend>Campo {i + 1}</legend>
            <div className="g-grid">
              <label>
                Clave
                <input
                  required
                  maxLength={40}
                  pattern="[a-z][a-z0-9_]{0,39}"
                  autoComplete="off"
                  autoCapitalize="none"
                  spellCheck={false}
                  placeholder="uso_previsto"
                  title="Empezá por una letra y usá minúsculas, números o guiones bajos."
                  value={c.clave}
                  onChange={(e) => actualizar(id, { clave: e.target.value })}
                />
              </label>
              <label>
                Etiqueta
                <input
                  required
                  maxLength={120}
                  value={c.etiqueta}
                  placeholder="¿Qué uso tendrá el inmueble?"
                  onChange={(e) => actualizar(id, { etiqueta: e.target.value })}
                />
              </label>
            </div>
            <div className="g-grid">
              <label>
                Tipo de respuesta
                <select
                  value={c.tipo}
                  onChange={(e) => actualizar(id, { tipo: e.target.value as Campo['tipo'] })}
                >
                  {Object.entries(tiposCampo).map(([clave, nombre]) => (
                    <option key={clave} value={clave}>
                      {nombre}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Adjunto relacionado
                <select
                  value={c.requisito}
                  onChange={(e) => actualizar(id, { requisito: e.target.value })}
                >
                  <option value="">Sin relación</option>
                  {huerfano && (
                    <option value={c.requisito} disabled>
                      {c.requisito} · retirado
                    </option>
                  )}
                  {requisitos.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {huerfano && (
              <p className="error">
                El requisito ya no existe. Elegí otro adjunto o quitá la relación.
              </p>
            )}
            <div className="row g-between">
              <label className="g-check">
                <input
                  type="checkbox"
                  checked={c.obligatorio}
                  onChange={(e) => actualizar(id, { obligatorio: e.target.checked })}
                />
                Obligatorio al presentar
              </label>
              <button
                type="button"
                className="secondary g-danger"
                aria-label={'Quitar campo ' + (i + 1)}
                onClick={() => cambiar(filas.filter((f) => f.id !== id))}
              >
                <Trash2 size={16} />
                Quitar
              </button>
            </div>
          </fieldset>
        )
      })}
      <div>
        <button
          className="secondary"
          type="button"
          disabled={ocupado || filas.length >= 30}
          onClick={agregar}
        >
          <Plus size={16} />
          Agregar campo
        </button>
      </div>
    </section>
  )
}

function EditorTramite({ tipo, terminar }: { tipo: Tramite | null; terminar: () => void }) {
  const { aviso, ocupado, ejecutar } = useOperacion()
  const [requisitos, definir] = useState(tipo?.requisitos.join('\n') ?? '')
  const [filas, editar] = useState<FilaCampo[]>(() =>
    (tipo?.campos ?? []).map((campo, id) => ({ campo, id })),
  )
  return (
    <form
      className="g-paper g-stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        const num = (clave: string) => (valor(f, clave) ? Number(valor(f, clave)) : null)
        void ejecutar(async () => {
          const campos = filas.map(({ campo }) => ({ ...campo, etiqueta: campo.etiqueta.trim() }))
          const adjuntos = lineas(requisitos)
          if (campos.some((c) => ['constructor', 'prototype'].includes(c.clave)))
            throw new Error('Elegí una clave diferente de «constructor» y «prototype».')
          if (new Set(campos.map((c) => c.clave)).size !== campos.length)
            throw new Error('Cada campo debe tener una clave distinta.')
          if (campos.some((c) => !c.etiqueta))
            throw new Error('Escribí una etiqueta para cada campo.')
          if (campos.some((c) => c.requisito && !adjuntos.includes(c.requisito)))
            throw new Error('Revisá los adjuntos relacionados antes de publicar.')
          await api('/admin/tramites', 'POST', {
            ...Object.fromEntries(f),
            id: tipo?.id,
            requisitos: adjuntos,
            campos,
            pasos: lineas(valor(f, 'pasos')),
            activo: f.has('activo'),
            plazo_dias: num('plazo_dias'),
            costo_uyu: num('costo_uyu'),
          })
          terminar()
        })
      }}
    >
      <div className="row g-between">
        <h2>{tipo ? 'Nueva versión · ' + (tipo.version + 1) : 'Crear trámite'}</h2>
        <button type="button" className="secondary" disabled={ocupado} onClick={terminar}>
          Cancelar
        </button>
      </div>
      <div className="g-grid">
        <label>
          Nombre local
          <input required name="nombre" maxLength={150} defaultValue={tipo?.nombre} />
        </label>
        <label>
          Referencia original
          <input required name="origen" maxLength={150} defaultValue={tipo?.origen} />
        </label>
        <AreaSelect valor={tipo?.area} />
      </div>
      <div className="g-grid">
        <label>
          Requisitos de adjuntos, uno por línea
          <textarea
            name="requisitos"
            rows={4}
            value={requisitos}
            onChange={(e) => definir(e.target.value)}
          />
        </label>
        <label>
          Pasos informativos, uno por línea
          <textarea name="pasos" rows={4} defaultValue={tipo?.pasos.join('\n')} />
        </label>
      </div>
      <EditorCampos
        filas={filas}
        requisitos={Array.from(new Set(lineas(requisitos)))}
        cambiar={editar}
        ocupado={ocupado}
      />
      <div className="g-grid">
        <label>
          Inicio de vigencia
          <input type="date" name="desde" defaultValue={tipo?.desde ?? ''} />
        </label>
        <label>
          Fin de vigencia
          <input type="date" name="hasta" defaultValue={tipo?.hasta ?? ''} />
        </label>
        <label>
          Plazo en días
          <input
            type="number"
            min={1}
            max={3650}
            name="plazo_dias"
            defaultValue={tipo?.plazo_dias ?? ''}
          />
        </label>
        <label>
          Costo en UYU
          <input
            type="number"
            min={0}
            step="0.01"
            name="costo_uyu"
            defaultValue={tipo?.costo_uyu ?? ''}
          />
        </label>
      </div>
      <label className="g-check">
        <input name="activo" type="checkbox" defaultChecked={tipo?.activo} /> Habilitar el trámite
      </label>
      <p className="g-muted">
        La nueva versión se aplica a las próximas solicitudes. Los borradores de versiones
        anteriores deberán iniciarse de nuevo.
      </p>
      <Motivo ocupado={ocupado} texto="Publicar versión" />
      {aviso}
    </form>
  )
}

export function Catalogo() {
  const [editor, cambiar] = useState<Tramite | null | undefined>()
  if (editor !== undefined)
    return <EditorTramite tipo={editor} terminar={() => cambiar(undefined)} />
  return (
    <div className="g-paper g-stack">
      <div className="row g-between">
        <h2>Catálogo de trámites</h2>
        <button className="primary" onClick={() => cambiar(null)}>
          <Plus size={17} />
          Crear trámite
        </button>
      </div>
      <Cargar<Tramite[]> ruta="/admin/tramites">
        {(tipos) =>
          tipos.length ? (
            tipos.map((t) => (
              <div key={t.id} className="g-entry">
                <div>
                  <strong>{t.nombre}</strong> · v{t.version}
                  <p className="g-muted">
                    {t.area} · {t.activo ? 'Habilitado' : 'Inactivo'} · {t.requisitos.length}{' '}
                    requisitos · {t.campos?.length ?? 0} campos
                  </p>
                </div>
                <button
                  className="secondary"
                  onClick={() => cambiar(t)}
                  aria-label={'Editar ' + t.nombre}
                >
                  Editar
                </button>
              </div>
            ))
          ) : (
            <p>El catálogo aún no tiene trámites.</p>
          )
        }
      </Cargar>
    </div>
  )
}

function EditorUsuario({
  usuario,
  roles,
  terminar,
}: {
  usuario: User
  roles: string[]
  terminar: () => void
}) {
  const { aviso, ocupado, ejecutar } = useOperacion()
  return (
    <form
      className="g-paper g-stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void ejecutar(async () => {
          await api('/usuarios/' + usuario.id, 'PATCH', {
            ...Object.fromEntries(f),
            activo: f.has('activo'),
            roles: f.getAll('roles'),
          })
          terminar()
        })
      }}
    >
      <div className="row g-between">
        <h2>{usuario.nombre}</h2>
        <button type="button" className="secondary" disabled={ocupado} onClick={terminar}>
          Cancelar
        </button>
      </div>
      <p>{usuario.email}</p>
      <label>
        Nombre completo
        <input name="nombre" required maxLength={120} defaultValue={usuario.nombre} />
      </label>
      <fieldset className="g-stack">
        <legend>Roles</legend>
        <div className="row">
          {roles
            .filter((r) => r !== 'admin')
            .map((r) => (
              <label className="g-check" key={r}>
                <input
                  type="checkbox"
                  name="roles"
                  value={r}
                  defaultChecked={usuario.roles.includes(r)}
                />
                {humanizar(r)}
              </label>
            ))}
        </div>
      </fieldset>
      <div className="g-grid">
        <AreaSelect valor={usuario.area} interna />
        <label>
          Localidad
          <input
            name="localidad"
            maxLength={120}
            placeholder="Todas las localidades"
            defaultValue={usuario.localidad}
          />
        </label>
      </div>
      <label className="g-check">
        <input type="checkbox" name="activo" defaultChecked={usuario.activo} />
        Cuenta activa
      </label>
      <p className="g-muted">
        Los cambios cierran las sesiones abiertas. Los perfiles internos requieren un segundo factor
        configurado.
      </p>
      <Motivo ocupado={ocupado} texto="Guardar permisos" />
      {aviso}
    </form>
  )
}
export function Usuarios({ user }: { user: User }) {
  const [editor, cambiar] = useState<number>()
  const [q, buscar] = useState('')
  const [rol, filtrar] = useState('')
  return (
    <Cargar<string[]> ruta="/roles">
      {(roles) =>
        editor ? (
          <Cargar<User> ruta={'/usuarios/' + editor}>
            {(u) => <EditorUsuario usuario={u} roles={roles} terminar={() => cambiar(undefined)} />}
          </Cargar>
        ) : (
          <ListadoUsuarios {...{ user, q, buscar, rol, filtrar, roles, cambiar }} />
        )
      }
    </Cargar>
  )
}

function ListadoUsuarios({
  user,
  q,
  buscar,
  rol,
  filtrar,
  roles,
  cambiar,
}: {
  user: User
  q: string
  buscar: (q: string) => void
  rol: string
  filtrar: (rol: string) => void
  roles: string[]
  cambiar: (id: number) => void
}) {
  return (
    <section className="g-paper g-stack">
      <div className="row g-between">
        <h2>Usuarios y permisos</h2>
        <label>
          Filtrar por rol
          <select value={rol} onChange={(e) => filtrar(e.target.value)}>
            <option value="">Todos los roles</option>
            {roles.map((r) => (
              <option key={r} value={r}>
                {humanizar(r)}
              </option>
            ))}
          </select>
        </label>
        <input
          aria-label="Buscar usuarios"
          placeholder="Nombre o correo"
          value={q}
          onChange={(e) => buscar(e.target.value)}
        />
      </div>
      <Cargar<User[]> ruta={rol ? '/usuarios?' + new URLSearchParams({ rol }) : '/usuarios'}>
        {(usuarios) => {
          const filas = usuarios.filter((u) =>
            (u.nombre + ' ' + u.email).toLocaleLowerCase().includes(q.trim().toLocaleLowerCase()),
          )
          return filas.length ? (
            filas.map((u) => (
              <div className="g-entry" key={u.id}>
                <div>
                  <strong>{u.nombre}</strong> · {u.email}
                  <p className="g-muted">
                    {u.is_superuser ? 'Superadministrador' : u.roles.map(humanizar).join(', ')}{' '}
                    {u.area && ' · ' + u.area} {u.localidad && ' · ' + u.localidad}{' '}
                    {!u.activo && ' · Inactivo'}
                  </p>
                </div>
                {u.id === user.id ? (
                  <span className="g-muted">Tu cuenta</span>
                ) : u.roles.includes('admin') ? (
                  <span className="g-muted">Gestión por consola</span>
                ) : (
                  <button
                    className="secondary"
                    onClick={() => cambiar(u.id)}
                    aria-label={'Editar ' + u.nombre}
                  >
                    Editar
                  </button>
                )}
              </div>
            ))
          ) : (
            <p>Sin coincidencias.</p>
          )
        }}
      </Cargar>
    </section>
  )
}

export function Areas() {
  const [revision, refrescar] = useState(0)
  const [area, cambiar] = useState<Area>()
  const { ejecutar, aviso, ocupado, limpiar } = useOperacion()
  return (
    <div className="g-columns">
      <section className="g-paper g-stack">
        <h2>Áreas de atención</h2>
        <Cargar<Area[]> ruta="/areas" revision={revision}>
          {(areas) =>
            areas.length ? (
              areas.map((a) => (
                <div className="g-entry" key={a.nombre}>
                  <div>
                    <strong>{a.nombre}</strong> · {a.activa ? 'Activa' : 'Inactiva'}
                  </div>
                  <button
                    className="secondary"
                    onClick={() => {
                      cambiar(a)
                      limpiar()
                    }}
                  >
                    Editar
                  </button>
                </div>
              ))
            ) : (
              <p>Creá la primera área para poder habilitar trámites.</p>
            )
          }
        </Cargar>
      </section>
      <form
        className="g-paper g-stack"
        key={area?.nombre ?? revision}
        onSubmit={(e) => {
          e.preventDefault()
          const f = new FormData(e.currentTarget)
          void ejecutar(async () => {
            await api('/areas', 'POST', { ...Object.fromEntries(f), activa: f.has('activa') })
            cambiar(undefined)
            refrescar((n) => n + 1)
          }, 'Área guardada.')
        }}
      >
        <div className="row g-between">
          <h2>{area ? 'Editar área' : 'Nueva área'}</h2>
          {area && (
            <button
              type="button"
              className="secondary"
              onClick={() => {
                cambiar(undefined)
                limpiar()
              }}
            >
              Cancelar
            </button>
          )}
        </div>
        <label>
          Nombre
          <input
            required
            name="nombre"
            readOnly={!!area}
            maxLength={100}
            defaultValue={area?.nombre}
          />
        </label>
        <label className="g-check">
          <input name="activa" type="checkbox" defaultChecked={area?.activa ?? true} />
          Área activa
        </label>
        <Motivo ocupado={ocupado} texto="Guardar área" />
        {aviso}
      </form>
    </div>
  )
}

interface Registro {
  id: number
  usuario_id: number | null
  fecha: string
  accion: string
  objeto: string
  motivo: string
  area: string
  roles: string[]
  solicitud: string
  cambios: Record<string, unknown>
}
export function Auditoria() {
  return (
    <section className="g-paper g-stack">
      <div className="row">
        <ShieldCheck size={20} />
        <h2>Últimos 200 eventos</h2>
      </div>
      <Cargar<Registro[]> ruta="/auditoria">
        {(datos) =>
          datos.length ? (
            datos.map((r) => (
              <details key={r.id} className="g-rule">
                <summary>
                  {hora(r.fecha)} · {humanizar(r.accion)} · {r.objeto}
                </summary>
                <div className="g-stack">
                  <p>
                    {r.usuario_id ? 'Usuario ' + r.usuario_id : 'Sistema'} · {r.roles.join(', ')}{' '}
                    {r.area}
                  </p>
                  {r.motivo && <p>{r.motivo}</p>}
                  {Object.keys(r.cambios).length > 0 && (
                    <pre>{JSON.stringify(r.cambios, null, 2)}</pre>
                  )}
                  <small>Solicitud {r.solicitud}</small>
                </div>
              </details>
            ))
          ) : (
            <p>No se registraron eventos.</p>
          )
        }
      </Cargar>
    </section>
  )
}
