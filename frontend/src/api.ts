import { useEffect, useState } from 'react'
type PublicConfig = { api: string; allowed: string; site: string }
const runtime = (window as Window & { VISOR_CONFIG?: PublicConfig }).VISOR_CONFIG
const base = runtime?.api || import.meta.env.PUBLIC_API_BASE_URL || '/api/v1'
const allowed = runtime?.allowed || import.meta.env.PUBLIC_ALLOWED_URLS || ''
const apiUrl = new URL(base, location.origin)
if (
  ![location.origin, ...allowed.split(',').map((s: string) => s.trim())].includes(apiUrl.origin) ||
  !['http:', 'https:'].includes(apiUrl.protocol) ||
  (location.protocol === 'https:' && apiUrl.protocol !== 'https:') ||
  apiUrl.username ||
  apiUrl.password ||
  apiUrl.search ||
  apiUrl.hash ||
  apiUrl.pathname.replace(/\/$/, '') !== '/api/v1'
)
  throw new Error('Revisá PUBLIC_API_BASE_URL y PUBLIC_ALLOWED_URLS')
export const prefix = (apiUrl.origin === location.origin ? '' : apiUrl.origin) + '/api/v1'
export const adminLogin = new URL('/admin/login', apiUrl).href
let csrf = ''
export async function api<T>(
  path: string,
  method = 'GET',
  data?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const headers = new Headers()
  if (method !== 'GET' && csrf) headers.set('X-CSRF-Token', csrf)
  if (data && !(data instanceof FormData)) headers.set('Content-Type', 'application/json')
  const deadline = AbortSignal.timeout(method === 'GET' ? 18000 : 100000)
  const r = await fetch(prefix + path, {
    credentials: 'include',
    method,
    headers,
    signal: signal ? AbortSignal.any([signal, deadline]) : deadline,
    body: data instanceof FormData ? data : JSON.stringify(data),
  })
  const value = await r.json().catch(() => null)
  if (!r.ok || !value) {
    if (r.status === 401 && path !== '/sesion') window.dispatchEvent(new Event('expired'))
    if (r.status === 404 && csrf && path !== '/sesion') {
      const session = await api<Session>('/sesion')
      if (!session.usuario) window.dispatchEvent(new Event('expired'))
    }
    throw new Error(value?.error || 'Servicio no disponible. Volvé a intentar.')
  }
  if (value.csrf !== undefined) csrf = value.csrf || ''
  return value as T
}
export function useData<T>(path: string, revision = 0) {
  const [state, set] = useState<{ path: string; data?: T; error?: string }>({ path: '' })
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    const { signal } = controller
    set({ path })
    api<T>(path, 'GET', undefined, signal)
      .then((data) => {
        if (!signal.aborted) set({ data, path })
      })
      .catch((e) => {
        if (!signal.aborted) set({ path, error: message(e) })
      })
    return () => controller.abort()
  }, [path, revision])
  return state.path === path ? state : { path }
}
export function message(e: unknown) {
  return e instanceof Error && !(e instanceof TypeError || e instanceof DOMException)
    ? e.message
    : 'No se pudo conectar. Volvé a intentar.'
}
export const date = (v: string) =>
  v
    ? new Date(v.length === 10 ? v + 'T12:00:00Z' : v).toLocaleDateString('es-UY', {
        timeZone: 'America/Montevideo',
      })
    : 'Sin fecha'
export const number = (n: number) => n.toLocaleString('es-UY', { maximumFractionDigits: 2 })
export interface User {
  id: number
  username?: string | null
  is_superuser?: boolean
  nombre: string
  email: string
  roles: string[]
  area: string
  localidad: string
  activo: boolean
}
export interface Session {
  usuario: User | null
  csrf: string
}
export interface Layer {
  id: string
  nombre: string
  zoom_min: number
  opacidad: number
  color: string
  leyenda: string
  atribucion: string
  visible: boolean
  version: number
  fecha: string
  vigente: boolean
  tipo: string
  orden: number
}
export interface Catalog {
  items: Layer[]
  localidades: string[]
  ensayo: boolean
  muestra_minas?: boolean
}
export interface Parcel {
  id: number
  numero: string
  localidad: string
  direccion: string
  seccion: string
  zona: string
  referencia: string
  unidad: string
  version: number
  bbox: [number, number, number, number]
}
export interface Results {
  items: Parcel[]
  pagina: number
  limite: number
  total: number
}
export interface Detail extends Parcel {
  minas?: {
    manzana: string
    regimen: string
    categoria: string | null
    direcciones: string[]
    sitios: string[]
  }
  fuente: string
  fecha: string
  vigente: boolean
  superficie_m2: number
  superficie_oficial_m2: number | null
  revision: boolean
  estado_normativa: string
  area_afectada_m2: number
  normativa: {
    actividad: string
    excepcion: string
    nombre: string
    articulo: string
    fuente: string
    fecha: string
    version: number
    area_m2: number
    borde: boolean
    vigente: boolean
    parametros: Record<string, string | number>
    documento: string | null
  }[]
}
