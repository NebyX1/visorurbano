import { useState } from 'react'
import { ArrowLeft, ArrowUpRight, ChevronRight, Landmark, MapPinned, Search } from 'lucide-react'
import { type Detail, type Layer, number } from './api'
import minas from './minas.json'

export const proyecto =
  'https://visualizador.ide.uy/ideuy/core/load_public_project/intendencialavalleja/'
const catalogo = 'https://catalogodatos.gub.uy/dataset/'
const catastro = catalogo + 'direccion-nacional-de-catastro-shapes-del-parcelario-rural-y-urbano'
const direcciones =
  catalogo + 'ide-direcciones-geograficas-del-uruguay/resource/0d5a007d-d01b-4fa6-9bdd-7fd08c68fb3d'

export const teselasMinas = '/minas/vuelo-2025/{z}/{x}/{y}.jpg'
export const imagenMinas = '/minas/vuelo-2025/17/45424/78879.jpg'
export const vueloMinas: Layer = {
  id: 'ide-vuelo',
  nombre: 'Foto aérea · 2025',
  leyenda: 'Vuelo de Minas · 9 hojas de la IDE',
  atribucion: 'IDE Uruguay',
  fecha: '2025-12-04',
  tipo: 'imagen',
  zoom_min: 12,
  opacidad: 1,
  color: '#536981',
  orden: 0,
  visible: true,
  version: 1,
  vigente: true,
}
export const geositiosMinas: Layer = {
  id: 'ide-sitios',
  nombre: 'Geositios',
  leyenda: 'Patrimonio cultural',
  atribucion: 'Turismo de Lavalleja · IDE',
  fecha: '2026-05-15',
  tipo: 'puntos',
  zoom_min: 16,
  opacidad: 1,
  color: '#087768',
  orden: 3,
  visible: true,
  version: 1,
  vigente: true,
}
export const puertasMinas: Layer = {
  id: 'ide-puertas',
  nombre: 'Números de puerta',
  leyenda: 'Numeración de las direcciones',
  atribucion: 'IDE Uruguay · Direcciones de Lavalleja',
  fecha: '2026-10-01',
  tipo: 'puntos',
  zoom_min: 18,
  opacidad: 1,
  color: '#183880',
  orden: 4,
  visible: false,
  version: 1,
  vigente: true,
}

export function nombreCorto(nombre: string) {
  const abreviados: Record<string, string> = {
    'Catedral de la Inmaculada Concepción de Minas': 'Catedral de Minas',
    'Edificio Escuela 1 de Prácticas "Artigas"': 'Escuela Artigas',
    'Edificio Escuela 8 "Guillermo Cuadri"': 'Escuela Guillermo Cuadri',
    'Museo Alfajores de las Sierras de Minas': 'Museo de los Alfajores',
  }
  return abreviados[nombre] ?? nombre
}

export function enlaceFicha(d: Detail) {
  return d.minas ? '/?datos=ide&numero=' + encodeURIComponent(d.numero) : '/?padron=' + d.id
}

export function AbrirMinas() {
  return (
    <a className="abrir-minas" href="/?datos=ide">
      <MapPinned />
      <span>
        Ver Minas con datos reales
        <small>IDE Uruguay · Catastro · Foto aérea</small>
      </span>
      <ChevronRight className="push" />
    </a>
  )
}

export function FuentesMinas() {
  return (
    <p className="fuentes-minas">
      <a href={proyecto} target="_blank" rel="noreferrer">
        IDE Lavalleja <ArrowUpRight />
      </a>
      <a href={catastro} target="_blank" rel="noreferrer">
        Catastro <ArrowUpRight />
      </a>
      <a href={direcciones} target="_blank" rel="noreferrer">
        Direcciones <ArrowUpRight />
      </a>
    </p>
  )
}

const sitiosConFicha = minas.sitios.filter((s) => s.numero)
const destacados = sitiosConFicha.filter((s) => s.numero && [4063, 5053, 5342].includes(s.numero))

export function BuscarMinas({ initial, buscar }: { initial: string; buscar: (q: string) => void }) {
  const [q, setQ] = useState(initial)
  const [verTodos, mostrarTodos] = useState(false)
  return (
    <>
      <search className="buscar-minas">
        <form
          className="lookup"
          method="get"
          action="/"
          aria-labelledby="titulo-minas"
          onSubmit={(e) => {
            e.preventDefault()
            buscar(q.trim())
          }}
        >
          <input type="hidden" name="datos" value="ide" />
          <div className="portada-minas">
            <MapPinned />
            <div>
              <h1 id="titulo-minas">Centro de Minas</h1>
              <p>{number(minas.total)} padrones · Muestra de datos reales</p>
            </div>
          </div>
          <label htmlFor="buscar-ide">Padrón, dirección o lugar</label>
          <div className="buscar-ide">
            <input
              type="search"
              id="buscar-ide"
              name="q"
              maxLength={120}
              value={q}
              placeholder="Ej. 5342 o Lavalleja 572"
              enterKeyHint="search"
              autoCorrect="off"
              autoCapitalize="none"
              spellCheck={false}
              onChange={(e) => setQ(e.currentTarget.value)}
            />
            <button className="primary" type="submit" aria-label="Buscar">
              <Search />
            </button>
          </div>
        </form>
      </search>
      <section className="atajos-minas">
        <div className="row between">
          <h2>Explorá el centro</h2>
          <button
            type="button"
            className="link"
            aria-expanded={verTodos}
            onClick={() => mostrarTodos(!verTodos)}
          >
            {verTodos ? 'Ver menos' : `Ver todos (${sitiosConFicha.length})`}
          </button>
        </div>
        {(verTodos ? sitiosConFicha : destacados).map((s) => (
          <button type="button" key={s.nombre} onClick={() => buscar(String(s.numero))}>
            <Landmark />
            <span>{nombreCorto(s.nombre)}</span>
            <small>Padrón {s.numero}</small>
            <ChevronRight />
          </button>
        ))}
      </section>
    </>
  )
}

export function DetalleMinas({ d }: { d: Detail }) {
  const m = d.minas!
  return (
    <>
      <p className="alcance-minas">
        La categoría de suelo es informativa. La viabilidad de una actividad requiere evaluación
        técnica.
      </p>
      <h2 className="heading">Direcciones de la IDE</h2>
      {m.direcciones.length ? (
        <ul className="direcciones-minas">
          {m.direcciones.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
      ) : (
        <p>Sin puntos de dirección dentro de este padrón.</p>
      )}
      <small>Direcciones y geositios vinculados por su ubicación dentro del polígono.</small>
      <FuentesMinas />
    </>
  )
}

export function VolverEnsayo() {
  return (
    <a href="/" className="salir-minas">
      <ArrowLeft />
      Ver padrones de prueba
    </a>
  )
}
