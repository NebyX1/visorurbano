import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import Gestion from './Gestion'
import { Catalogo } from './GestionAdmin'
import { normalizar, type Campo } from './GestionComun'
import type { Detail, User } from './api'

const user: User = {
  id: 10,
  nombre: 'Cuenta de prueba',
  email: 'prueba@ensayo.invalid',
  roles: ['solicitante'],
  area: '',
  localidad: '',
  activo: true,
}
const padron: Detail = {
  id: 78,
  numero: '1234',
  localidad: 'Minas',
  direccion: 'Calle de ensayo',
  seccion: '01',
  zona: 'Urbana',
  referencia: 'MIN-1234',
  unidad: '',
  version: 7,
  bbox: [0, 0, 1, 1],
  fuente: 'Datos de ensayo',
  fecha: '2026-11-10',
  vigente: true,
  superficie_m2: 56,
  superficie_oficial_m2: null,
  revision: true,
  estado_normativa: 'Sin datos',
  area_afectada_m2: 0,
  normativa: [],
}
const tipo = {
  id: 9,
  nombre: 'Consulta de viabilidad',
  area: 'Urbanismo',
  origen: 'Ensayo',
  version: 3,
  requisitos: [],
  pasos: [],
  activo: true,
  plazo_dias: null,
  costo_uyu: null,
}
const borrador = {
  id: 14,
  numero: null,
  estado: 'borrador',
  canal: 'web',
  area: tipo.area,
  padron_id: 78,
  padron: '1234',
  localidad: 'Minas',
  tipo: tipo.nombre,
  asignado_id: null,
  fecha: '2026-12-13T15:42:00Z',
  vence: null,
  acciones: ['presentar'],
  tramite: tipo,
  version_padron: 7,
  titular: user.nombre,
  detalle: 'Ensayo urbano',
  representado: '',
  editable: true,
  historial: [],
  adjuntos: [],
  documentos: [],
  bloqueo: '',
  observado: null,
}

function simular() {
  const fetcher = vi.fn(async (path: string, init: RequestInit) => {
    const url = new URL(path, 'https://ensayo.invalid')
    const ruta = url.pathname.replace('/api/v1', '')
    if (ruta === '/tramites') return Response.json([tipo])
    if (ruta === '/expedientes' && init.method === 'GET')
      return Response.json({ items: [borrador], pagina: 1, total: 1 })
    if (ruta === '/expedientes/14/acciones')
      return Response.json({
        ...borrador,
        numero: 'VU-2026-0000014',
        estado: 'presentado',
        editable: false,
        acciones: [],
      })
    if (ruta === '/expedientes/14' || ruta === '/expedientes') return Response.json(borrador)
    return Response.json({ error: 'Sin permiso' }, { status: 403 })
  })
  vi.stubGlobal('fetch', fetcher)
  return fetcher
}
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('inicia desde la ficha y conserva el padrón, la versión y el tipo hasta la presentación', async () => {
  const fetcher = simular()
  render(<Gestion user={user} padron={padron} volver={vi.fn()} />)
  expect(screen.getByText('Padrón 1234')).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Auditoría' })).toBeNull()
  fireEvent.change(await screen.findByLabelText('Detalle de la solicitud'), {
    target: { value: 'Ensayo urbano' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Crear borrador' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Presentar' }))
  expect(await screen.findByText('VU-2026-0000014')).toBeTruthy()
  const envios = fetcher.mock.calls.filter(([, init]) => init.method === 'POST')
  expect(envios).toHaveLength(2)
  expect(JSON.parse(String(envios[0][1].body))).toMatchObject({
    padron_id: 78,
    version_padron: 7,
    tramite_id: 9,
    detalle: 'Ensayo urbano',
  })
  expect(JSON.parse(String(envios[1][1].body))).toEqual({ accion: 'presentar' })
})

it('conserva el filtro al volver de un expediente y codifica caracteres especiales', async () => {
  const fetcher = simular()
  render(<Gestion user={user} padron={null} volver={vi.fn()} />)
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'A + B' } })
  fireEvent.click(screen.getByRole('button', { name: 'Buscar' }))
  fireEvent.click(await screen.findByText('Borrador 14'))
  fireEvent.click(await screen.findByRole('button', { name: 'Volver a la bandeja' }))
  await waitFor(() =>
    expect(
      fetcher.mock.calls.filter(([path]) => path === '/api/v1/expedientes?q=A+%2B+B&pagina=1'),
    ).toHaveLength(2),
  )
  expect(screen.getByDisplayValue('A + B')).toBeTruthy()
})

it('separa titular y funcionario en el ingreso presencial', async () => {
  const fetcher = simular()
  render(
    <Gestion
      user={{ ...user, roles: ['ventanilla'], area: 'Urbanismo' }}
      padron={padron}
      volver={vi.fn()}
    />,
  )
  fireEvent.change(await screen.findByLabelText('Correo del solicitante'), {
    target: { value: 'persona@ensayo.invalid' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Crear borrador' }))
  await screen.findByRole('button', { name: 'Presentar' })
  const submit = fetcher.mock.calls.find(([, init]) => init.method === 'POST')
  expect(JSON.parse(String(submit?.[1].body))).toMatchObject({
    titular_email: 'persona@ensayo.invalid',
  })
})

const campos: Campo[] = [
  { clave: 'uso', etiqueta: 'Uso previsto', obligatorio: true, tipo: 'texto', requisito: '' },
  { clave: 'area', etiqueta: 'Área aproximada', obligatorio: false, tipo: 'numero', requisito: '' },
  { clave: 'fecha', etiqueta: 'Fecha propuesta', obligatorio: false, tipo: 'fecha', requisito: '' },
  { clave: 'reforma', etiqueta: '¿Hay reforma?', obligatorio: true, tipo: 'si_no', requisito: '' },
]

it('guarda respuestas parciales, permite editarlas y valida los obligatorios al presentar', async () => {
  const tramite = { ...tipo, campos }
  let respuestas: Record<string, string> = {}
  const envios: string[] = []
  vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
    if (path.endsWith('/tramites')) return Response.json([tramite])
    if (init.body) {
      const data = JSON.parse(String(init.body))
      if (data.respuestas) respuestas = data.respuestas
      envios.push(init.method!)
    }
    const caso = { ...borrador, tramite, respuestas }
    return Response.json(
      path.endsWith('/acciones')
        ? { ...caso, editable: false, acciones: [], estado: 'presentado', numero: 'VU-2026-01' }
        : caso,
    )
  })
  render(<Gestion user={user} padron={padron} volver={vi.fn()} />)
  fireEvent.change(await screen.findByLabelText('Área aproximada'), { target: { value: '18,50' } })
  fireEvent.change(screen.getByLabelText('Fecha propuesta'), { target: { value: '2026-12-13' } })
  fireEvent.change(screen.getByLabelText('¿Hay reforma?'), { target: { value: 'no' } })
  fireEvent.click(screen.getByRole('button', { name: 'Crear borrador' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Presentar' }))
  expect((await screen.findByRole('alert')).textContent).toContain('Uso previsto')
  expect(respuestas).toEqual({ area: '18.50', fecha: '2026-12-13', reforma: 'no' })
  expect(envios).toEqual(['POST'])
  fireEvent.change(screen.getByLabelText('Uso previsto'), { target: { value: 'Vivienda' } })
  fireEvent.change(screen.getByLabelText('Fecha propuesta'), { target: { value: '' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar cambios' }))
  await screen.findByText('Cambios guardados.')
  expect(respuestas).toEqual({ area: '18.50', reforma: 'no', uso: 'Vivienda' })
  fireEvent.click(screen.getByRole('button', { name: 'Presentar' }))
  await screen.findByText('Respuestas del formulario · v3')
  expect(envios).toEqual(['POST', 'PATCH', 'POST'])
  expect(screen.getByText('Vivienda')).toBeTruthy()
  expect(screen.getByText('18,50')).toBeTruthy()
  expect(screen.getByText('No')).toBeTruthy()
  expect(screen.getByText('Sin respuesta')).toBeTruthy()
  expect(screen.queryByLabelText('Uso previsto')).toBeNull()
})

it('limita el formato decimal y envía solo claves de la versión elegida', () => {
  expect(normalizar(campos, { area: '0', otra: 'no' })).toEqual({ area: '0' })
  for (const area of ['-10', '1.123', '12345678901', '3e4'])
    expect(() => normalizar(campos, { area })).toThrow('Área aproximada')
})

it('publica campos vinculados a requisitos y rechaza claves duplicadas o reservadas', async () => {
  const original = { ...tipo, requisitos: ['Plano'], campos: [campos[0]] }
  const publicaciones: unknown[] = []
  vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
    if (path.endsWith('/areas')) return Response.json([{ nombre: tipo.area, activa: true }])
    if (init.body) publicaciones.push(JSON.parse(String(init.body)))
    return Response.json([original])
  })
  render(<Catalogo />)
  fireEvent.click(await screen.findByRole('button', { name: 'Editar ' + tipo.nombre }))
  await screen.findByRole('combobox', { name: 'Área' })
  fireEvent.click(screen.getByRole('button', { name: 'Agregar campo' }))
  const clave = screen.getAllByLabelText('Clave')[1]
  fireEvent.change(clave, { target: { value: 'uso' } })
  fireEvent.change(screen.getAllByLabelText('Etiqueta')[1], {
    target: { value: 'Área aproximada' },
  })
  fireEvent.change(screen.getAllByRole('combobox', { name: 'Tipo de respuesta' })[1], {
    target: { value: 'numero' },
  })
  fireEvent.change(screen.getAllByRole('combobox', { name: 'Adjunto relacionado' })[1], {
    target: { value: 'Plano' },
  })
  fireEvent.change(screen.getByLabelText('Motivo del cambio'), {
    target: { value: 'Nueva edición' },
  })
  const publicar = screen.getByRole('button', { name: 'Publicar versión' })
  fireEvent.click(publicar)
  await screen.findByText('Cada campo debe tener una clave distinta.')
  fireEvent.change(clave, { target: { value: 'prototype' } })
  fireEvent.click(publicar)
  await screen.findByText('Elegí una clave diferente de «constructor» y «prototype».')
  expect(publicaciones).toHaveLength(0)
  fireEvent.change(clave, { target: { value: 'area' } })
  fireEvent.click(publicar)
  await screen.findByText('Catálogo de trámites')
  expect(publicaciones).toHaveLength(1)
  expect(publicaciones[0]).toMatchObject({
    id: tipo.id,
    campos: [campos[0], { ...campos[1], requisito: 'Plano' }],
  })
})
