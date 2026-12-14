import { useEffect, useId, useRef, useState } from 'react'
import { Tab, TabList } from '@fluentui/react-components'
import {
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  Crosshair,
  Scan,
  Layers3,
  Shapes,
  X,
} from 'lucide-react'
import type { Layer } from './api'
import { imagenMinas, proyecto } from './Minas'

const compacto = '(max-width: 830px), (max-height: 540px)'

export function colorCapa(capa: Layer, foto: boolean) {
  if (capa.id === 'ide-minas' && !foto) return '#146863'
  if (capa.id === 'padrones' && foto) return '#ffdf83'
  return capa.color
}

export function colorSeleccion(foto: boolean) {
  return foto ? '#23f4ff' : '#0747ad'
}

type Props = {
  ortofoto: Layer
  ide: boolean
  fueraDeCobertura: boolean
  capas: Layer[]
  zoom: number
  cambiarCapa: (capa: Layer) => void
  cambiarFoto: (visible: boolean, destino?: 'centro' | 'cobertura') => void
  alAbrir: () => void
}

function Muestra({ capa, foto }: { capa: Layer; foto: boolean }) {
  return (
    <span
      aria-hidden="true"
      className={'clave-ide clave-' + capa.id}
      style={{ color: colorCapa(capa, foto) }}
    />
  )
}

export function PanelIDE({
  ortofoto,
  ide,
  fueraDeCobertura,
  capas,
  zoom,
  cambiarCapa,
  cambiarFoto,
  alAbrir,
}: Props) {
  const id = useId()
  const panel = useRef<HTMLDialogElement>(null)
  const contenido = useRef<HTMLDivElement>(null)
  const boton = useRef<HTMLButtonElement>(null)
  const [abierto, mostrar] = useState(false)
  const [leyenda, mostrarLeyenda] = useState(false)
  const foto = ortofoto.visible
  const ordenadas = capas.toReversed()

  function abrir() {
    const d = panel.current!
    if (d.open) return
    alAbrir()
    mostrarLeyenda(false)
    mostrar(true)
    // El mapa sigue disponible en escritorio. En una pantalla chica el panel ocupa casi todo el ancho.
    if (matchMedia(compacto).matches) d.showModal()
    else d.show()
    d.querySelector<HTMLButtonElement>('[role=tab]')?.focus({ preventScroll: true })
  }
  async function cerrar(devolverFoco = true) {
    const d = panel.current
    if (!d?.open || d.hasAttribute('data-closing')) return
    // Mantenemos el diálogo y su miniatura hasta que termine la salida, también en Firefox.
    d.setAttribute('data-closing', '')
    const salida = d.getAnimations()
    if (salida.length) await Promise.allSettled(salida.map((a) => a.finished))
    if (!d.isConnected || !d.hasAttribute('data-closing')) return
    d.close()
    d.removeAttribute('data-closing')
    if (devolverFoco) boton.current?.focus({ preventScroll: true })
  }
  useEffect(() => {
    const d = panel.current!
    if (!abierto) return
    const formato = matchMedia(compacto)
    function cambiarFormato() {
      cerrar(false)
    }
    function fuera(e: Event) {
      if (d.matches(':modal') || !(e.target instanceof Element) || d.contains(e.target)) return
      if (!e.target.closest('.navigation')) cerrar(false)
    }
    function escape(e: KeyboardEvent) {
      if (e.key === 'Escape' && d.open && !d.matches(':modal')) cerrar()
    }
    formato.addEventListener('change', cambiarFormato)
    document.addEventListener('pointerdown', fuera, true)
    document.addEventListener('focusin', fuera)
    document.addEventListener('keydown', escape)
    return () => {
      formato.removeEventListener('change', cambiarFormato)
      document.removeEventListener('pointerdown', fuera, true)
      document.removeEventListener('focusin', fuera)
      document.removeEventListener('keydown', escape)
    }
  }, [abierto])
  useEffect(() => {
    if (abierto) contenido.current?.scrollTo(0, 0)
  }, [leyenda, abierto])

  const miniatura = (
    <>
      <span className="recorte-ide">
        {abierto && <img src={imagenMinas} alt="" width="58" height="48" />}
      </span>
      <span>
        <strong>Ortofoto IDE 2025</strong>
        <small>Minas · 3,05 km²</small>
      </span>
    </>
  )

  return (
    <>
      <button
        type="button"
        ref={boton}
        className="pestana-ide"
        title="Ortofoto IDE 2025 y capas"
        aria-label="IDE 2025 · Capas y simbología"
        aria-haspopup="dialog"
        aria-controls={id}
        aria-expanded={abierto}
        tabIndex={abierto ? -1 : 0}
        onClick={abrir}
      >
        <Layers3 />
        <span>IDE 2025</span>
        <ChevronLeft />
      </button>
      <dialog
        ref={panel}
        id={id}
        className="panel-ide"
        aria-label="IDE 2025 · Capas y simbología"
        onClose={(e) => {
          if (!e.currentTarget.open) mostrar(false)
        }}
        onCancel={(e) => {
          e.preventDefault()
          cerrar()
        }}
        onClick={(e) => {
          if (e.target === e.currentTarget) cerrar()
        }}
      >
        <button
          className="plegar-ide"
          type="button"
          aria-label="Plegar panel IDE"
          onClick={() => cerrar()}
        >
          <ChevronRight />
        </button>
        <div className="hoja-ide">
          <div className="cabecera-ide">
            <TabList
              aria-label="Información del mapa"
              selectedValue={leyenda ? 'leyenda' : 'capas'}
              selectTabOnFocus
              onTabSelect={(_, data) => mostrarLeyenda(data.value === 'leyenda')}
            >
              <Tab id={id + '-capas'} value="capas" icon={<Layers3 />}>
                Capas
              </Tab>
              <Tab id={id + '-leyenda'} value="leyenda" icon={<Shapes />}>
                Simbología
              </Tab>
            </TabList>
            <button
              className="icon"
              type="button"
              aria-label="Cerrar panel IDE"
              onClick={() => cerrar()}
            >
              <X />
            </button>
          </div>
          <div className="contenido-ide" ref={contenido}>
            <section role="tabpanel" aria-labelledby={id + '-capas'} inert={leyenda}>
              <h2>Ortofotos</h2>
              <button
                type="button"
                className="foto-ide"
                role="switch"
                aria-checked={foto}
                aria-label="Ortofoto IDE 2025"
                onClick={() => {
                  cambiarFoto(!foto)
                  if (panel.current?.matches(':modal')) cerrar()
                }}
              >
                {miniatura}
                <span className="interruptor-ide" />
              </button>
              {foto && (fueraDeCobertura || zoom < ortofoto.zoom_min) && (
                <p role="status">
                  La foto cubre el centro de Minas. Elegí Ver cobertura para ubicarla.
                </p>
              )}
              <label className="opacidad-ide">
                Opacidad <span>{Math.round(ortofoto.opacidad * 100)} %</span>
                <input
                  type="range"
                  min="0"
                  max="100"
                  step="5"
                  disabled={!foto}
                  value={Math.round(ortofoto.opacidad * 100)}
                  onChange={(e) =>
                    cambiarCapa({ ...ortofoto, opacidad: e.currentTarget.valueAsNumber / 100 })
                  }
                />
              </label>
              <div className="vistas-ide">
                <button
                  type="button"
                  className="centrar-ide"
                  aria-label="Centrar en la ortofoto"
                  onClick={() => {
                    cambiarFoto(true, 'centro')
                    cerrar()
                  }}
                >
                  <Crosshair /> Centrar
                </button>
                <button
                  type="button"
                  className="cobertura-ide"
                  onClick={() => {
                    cambiarFoto(true, 'cobertura')
                    cerrar()
                  }}
                >
                  <Scan /> Ver cobertura
                </button>
              </div>
              <h2>{ide ? 'Capas de Minas' : 'Capas de ensayo'}</h2>
              {!ide && (
                <p>
                  La foto es real. Los padrones y la normativa son de prueba.{' '}
                  <a href="/?datos=ide">Cambiar a los padrones de Catastro</a>
                </p>
              )}
              {ordenadas.map((l) => (
                <button
                  key={l.id}
                  type="button"
                  className="fila-ide"
                  role="switch"
                  aria-checked={l.visible}
                  aria-label={'Mostrar ' + l.nombre}
                  onClick={() => cambiarCapa({ ...l, visible: !l.visible })}
                >
                  <Muestra capa={l} foto={foto} />
                  <span>
                    {l.nombre}
                    {l.visible && zoom < l.zoom_min && <small>Acercá el mapa</small>}
                  </span>
                  <span className="interruptor-ide" />
                </button>
              ))}
            </section>
            <section
              role="tabpanel"
              aria-labelledby={id + '-leyenda'}
              inert={!leyenda}
              tabIndex={leyenda ? 0 : undefined}
            >
              <h2>Símbolos del mapa</h2>
              <div className="fila-ide">
                <span
                  className="clave-ide clave-seleccion"
                  style={{ borderColor: colorSeleccion(foto) }}
                />
                Padrón seleccionado
              </div>
              {ordenadas.map((l) => (
                <div className="fila-ide" key={l.id}>
                  <Muestra capa={l} foto={foto} />
                  <span>
                    {l.leyenda}
                    <small>
                      {!l.visible
                        ? 'Capa oculta'
                        : zoom < l.zoom_min
                          ? 'Acercá el mapa'
                          : l.atribucion}
                    </small>
                  </span>
                </div>
              ))}
              <p>
                El vuelo de diciembre de 2025 cubre el centro de Minas y alrededores en esta
                muestra. {ide && 'Acercá el mapa para ver más números de puerta.'}
              </p>
            </section>
            <a className="fuente-ide" href={proyecto} target="_blank" rel="noreferrer">
              Fuente · IDE Lavalleja <ArrowUpRight />
            </a>
          </div>
        </div>
      </dialog>
    </>
  )
}
