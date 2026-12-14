import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { AdminCapas } from './AdminCapas'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('crea una capa temática sin publicarla y la deja seleccionada', async () => {
  let creada = false
  const capa = {
    id: 'tema-plazas',
    nombre: 'Plazas de ensayo',
    tipo: 'vector',
    visible: false,
    habilitada: true,
    color: '#396D9F',
    zoom_min: 12,
    orden: 6,
    opacidad: 0.6,
    version: null,
    fecha: null,
    versiones: [],
  }
  const fetcher = vi.fn(async (ruta: string, init: RequestInit) => {
    if (ruta !== '/api/v1/admin/capas') throw new Error('Ruta inesperada')
    if (init.method === 'POST') {
      creada = true
      return Response.json({ id: capa.id }, { status: 201 })
    }
    return Response.json({ items: creada ? [capa] : [], puede_crear: true })
  })
  vi.stubGlobal('fetch', fetcher)
  render(<AdminCapas />)
  fireEvent.click(await screen.findByText('Nueva capa temática'))
  fireEvent.change(screen.getByLabelText('Nombre público'), { target: { value: capa.nombre } })
  const codigo = screen.getByLabelText(/Código permanente/) as HTMLInputElement
  fireEvent.change(codigo, { target: { value: 'inválido con espacios' } })
  expect(codigo.validity.valid).toBe(false)
  fireEvent.change(codigo, { target: { value: 'plazas' } })
  fireEvent.change(screen.getByLabelText('Motivo del alta'), { target: { value: 'Control' } })
  fireEvent.click(screen.getByRole('button', { name: 'Crear capa' }))
  expect(await screen.findByRole('heading', { name: capa.nombre })).toBeTruthy()
  expect(screen.getByText(/Sin publicación/)).toBeTruthy()
  const posts = fetcher.mock.calls.filter(([, init]) => init.method === 'POST')
  expect(posts).toHaveLength(1)
  expect(JSON.parse(String(posts[0][1].body))).toEqual({
    nombre: capa.nombre,
    id: capa.id,
    motivo: 'Control',
  })
})

it('oculta el alta cuando el perfil sólo accede a normativa', async () => {
  vi.stubGlobal('fetch', async () => Response.json({ items: [], puede_crear: false }))
  render(<AdminCapas />)
  expect(await screen.findByText('Sin capas disponibles para tu perfil')).toBeTruthy()
  expect(screen.queryByText('Nueva capa temática')).toBeNull()
})
