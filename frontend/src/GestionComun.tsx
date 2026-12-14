import { useId, useState, type ReactNode } from 'react'
import { Spinner } from '@fluentui/react-components'
import { AlertCircle, CheckCircle2 } from 'lucide-react'
import { date, message, useData } from './api'

export interface Campo {
  clave: string
  etiqueta: string
  tipo: 'texto' | 'numero' | 'fecha' | 'si_no'
  obligatorio: boolean
  requisito: string
}

export type Respuestas = Record<string, string>

export interface Tramite {
  id: number
  nombre: string
  area: string
  origen: string
  version: number
  activo: boolean
  requisitos: string[]
  campos?: Campo[]
  pasos: string[]
  desde: string | null
  hasta: string | null
  plazo_dias: number | null
  costo_uyu: number | null
}
export interface Area {
  nombre: string
  activa: boolean
}
export const humanizar = (s: string) => s.charAt(0).toUpperCase() + s.slice(1).replaceAll('_', ' ')
export const hora = (s: string) =>
  new Date(s).toLocaleString('es-UY', {
    dateStyle: 'short',
    timeStyle: 'short',
    timeZone: 'America/Montevideo',
  })
export const valor = (form: FormData, nombre: string) => String(form.get(nombre) ?? '').trim()

export const respuesta = (datos: Respuestas, clave: string) =>
  Object.hasOwn(datos, clave) ? datos[clave] : ''

const patronDecimal = '[0-9]{1,10}([.,][0-9]{1,2})?'
const decimal = new RegExp('^' + patronDecimal + '$')

export function normalizar(campos: Campo[], datos: Respuestas) {
  const valores: Respuestas = {}
  for (const c of campos) {
    const v = respuesta(datos, c.clave).trim()
    if (!v) continue
    if (c.tipo === 'numero' && !decimal.test(v)) {
      throw new Error(
        'Revisá «' +
          c.etiqueta +
          '». Ingresá un número no negativo con hasta 10 enteros y 2 decimales.',
      )
    }
    if (c.tipo === 'fecha' && !/^\d{4}-\d{2}-\d{2}$/.test(v)) {
      throw new Error('Ingresá una fecha válida en «' + c.etiqueta + '».')
    }
    valores[c.clave] = c.tipo === 'numero' ? v.replace(',', '.') : v
  }
  return valores
}

function lectura(campo: Campo, valor: string) {
  if (!valor) return 'Sin respuesta'
  if (campo.tipo === 'fecha') return date(valor)
  if (campo.tipo === 'si_no') return valor === 'si' ? 'Sí' : 'No'
  if (campo.tipo === 'numero') return valor.replace('.', ',')
  return valor
}

type FormularioProps = {
  tramite: Tramite
  valores: Respuestas
  cambiar?: (datos: Respuestas) => void
  ocupado?: boolean
}

export function Formulario({ tramite, valores, cambiar, ocupado }: FormularioProps) {
  const prefijo = useId()
  const campos = tramite.campos ?? []
  if (!campos.length) return null
  if (!cambiar)
    return (
      <section className="g-stack g-rule">
        <h3>Respuestas del formulario · v{tramite.version}</h3>
        <dl className="g-stack g-respuestas">
          {campos.map((c) => (
            <div key={c.clave}>
              <dt>{c.etiqueta}</dt>
              <dd className="g-text">{lectura(c, respuesta(valores, c.clave))}</dd>
              {c.requisito && <small>Adjunto relacionado · {c.requisito}</small>}
            </div>
          ))}
        </dl>
      </section>
    )
  return (
    <fieldset className="g-stack" disabled={ocupado}>
      <legend>Formulario · v{tramite.version}</legend>
      <p className="g-muted">
        Podés guardar el borrador y completar las respuestas obligatorias antes de presentar.
      </p>
      {campos.map((c) => {
        const id = prefijo + '-' + c.clave
        const props = {
          id,
          'aria-describedby': id + '-ayuda',
          value: respuesta(valores, c.clave),
          onChange: (
            e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>,
          ) => cambiar({ ...valores, [c.clave]: e.target.value }),
        }
        return (
          <div className="g-respuesta" key={c.clave}>
            <label htmlFor={id}>{c.etiqueta}</label>
            <small id={id + '-ayuda'}>
              {c.obligatorio ? 'Obligatorio al presentar' : 'Opcional'}
              {c.tipo === 'numero' && ' · Hasta 10 enteros y 2 decimales'}
              {c.requisito && ' · Adjunto relacionado con ' + c.requisito}
            </small>
            {c.tipo === 'texto' ? (
              <textarea {...props} rows={2} maxLength={500} />
            ) : c.tipo === 'numero' ? (
              <input
                {...props}
                type="text"
                inputMode="decimal"
                pattern={patronDecimal}
                title="Número no negativo de hasta 10 enteros y 2 decimales"
                maxLength={13}
              />
            ) : c.tipo === 'fecha' ? (
              <input {...props} type="date" min="0001-01-01" max="9999-12-31" />
            ) : (
              <select {...props}>
                <option value="">Sin respuesta</option>
                <option value="si">Sí</option>
                <option value="no">No</option>
              </select>
            )}
          </div>
        )
      })}
    </fieldset>
  )
}

export function Cargar<T>({
  ruta,
  children,
  revision = 0,
}: {
  ruta: string
  children: (data: T) => ReactNode
  revision?: number
}) {
  const [intentos, cambiar] = useState(0)
  const { data, error } = useData<T>(ruta, revision + intentos)
  if (error)
    return (
      <div role="alert" className="row error">
        {error}
        <button className="secondary" onClick={() => cambiar((n) => n + 1)}>
          Reintentar
        </button>
      </div>
    )
  if (data === undefined) return <Spinner size="small" label="Cargando…" />
  return <>{children(data)}</>
}

export function useOperacion() {
  const [ocupado, esperar] = useState(false)
  const [error, fallo] = useState('')
  const [info, notificar] = useState('')
  async function ejecutar(fn: () => Promise<void>, exito = '') {
    if (ocupado) return
    esperar(true)
    fallo('')
    notificar('')
    try {
      await fn()
      notificar(exito)
    } catch (e) {
      fallo(message(e))
    } finally {
      esperar(false)
    }
  }
  const aviso = error ? (
    <p className="row error" role="alert">
      <AlertCircle size={17} />
      {error}
    </p>
  ) : info ? (
    <p className="row g-ok" role="status">
      <CheckCircle2 size={17} />
      {info}
    </p>
  ) : null
  return {
    ocupado,
    ejecutar,
    aviso,
    error,
    limpiar: () => {
      fallo('')
      notificar('')
    },
  }
}
