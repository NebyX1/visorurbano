import { lazy, Suspense, useEffect, useId, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { FluentProvider, webLightTheme, Spinner } from '@fluentui/react-components'
import {
  UserRound,
  Map as MapIcon,
  Files,
  ShieldCheck,
  CircleHelp,
  ChevronLeft,
  ChevronUp,
  LogOut,
  Info,
} from 'lucide-react'
import {
  api,
  adminLogin,
  useData,
  message,
  type Catalog,
  type User,
  type Session,
  type Results,
  type Detail,
  type Layer,
} from './api'
import { SearchForm, LayerPicker, Matches, Ficha, Trial, Hint, type Query } from './Panel'
import { Modal, Login, Help, Verify, About, Procedures } from './Dialogs'
import { MapView } from './MapView'
import {
  AbrirMinas,
  BuscarMinas,
  FuentesMinas,
  geositiosMinas,
  puertasMinas,
  vueloMinas,
  VolverEnsayo,
} from './Minas'
import visorUrbano from './marcas/visor-urbano.svg?inline'
import bloomberg from './marcas/bloomberg-philanthropies.svg?inline'
import './style.css'
import './minas.css'
import './paneles.css'
import './panel-ide.css'

const marcasOriginales =
  (import.meta.env.VITE_MARCAS_ORIGINALES ?? (import.meta.env.DEV ? '1' : '0')) === '1'
const Gestion = lazy(() => import('./Gestion'))
const titles = {
  login: 'Acceso al visor',
  procedures: 'Trámites disponibles',
  verify: 'Verificar documento',
  help: 'Cómo usar el visor',
  about: 'Acerca de y créditos',
}
const empty: Query = { q: '', por: 'padron', localidad: '', pagina: 1 }
const ide = new URLSearchParams(location.search).get('datos') === 'ide'
type State = {
  query?: Query
  id?: number
  point?: Results
  gestion?: boolean
  start?: boolean
}
function read(): State {
  const p = new URLSearchParams(location.search)
  if (location.pathname === '/admin/dashboard' || p.get('gestion') === '1') return { gestion: true }
  if (ide && !history.state && (p.has('numero') || p.has('q'))) {
    return { query: { ...empty, q: p.get('numero') ?? p.get('q') ?? '' } }
  }
  return history.state || { id: Number(p.get('padron')) || undefined }
}

function ruta(next: State) {
  if (!ide) return next.id ? '/?padron=' + next.id : '/'
  const p = new URLSearchParams({ datos: 'ide' })
  if (next.id) p.set('padron', String(next.id))
  else if (next.query) p.set(/^\d+$/.test(next.query.q) ? 'numero' : 'q', next.query.q)
  return '/?' + p
}
export function App() {
  const [route, setRoute] = useState<State>(read)
  const [modal, open] = useState<keyof typeof titles | null>(
    location.pathname === '/verificar' ? 'verify' : null,
  )
  const [user, setUser] = useState<User | null>(null)
  const [expired, expire] = useState(false)
  const [loading, reload] = useState(0)
  const [zoom, setZoom] = useState(15)
  const [collapsed, collapse] = useState(false)
  const [expanded, expand] = useState(false)
  const [activity, setActivity] = useState('')
  const [error, warn] = useState('')
  const [layers, show] = useState<Layer[]>([])
  // El parcelario determina la identidad y la ficha. La foto es solo el fondo inicial.
  const [ortofoto, setOrtofoto] = useState({ ...vueloMinas, visible: ide })
  const panel = useRef<HTMLDivElement>(null)
  const consulta = useId()
  const afterLogin = useRef<() => void>(() => {})
  const catalog = useData<Catalog>(ide ? '/capas?datos=ide' : '/capas', loading)
  const { query, point } = route
  const fotoDisponible = !!catalog.data?.muestra_minas
  const muestra = ide && fotoDisponible
  const results = useData<Results>(
    !route.id && query
      ? '/padrones?' +
          new URLSearchParams({
            q: query.q,
            localidad: query.localidad,
            pagina: String(query.pagina),
            ...(ide ? { datos: 'ide' } : {}),
          })
      : '',
    loading,
  )
  const directo = ide && query && /^\d+$/.test(query.q) && results.data?.total === 1
  const id = route.id ?? (directo ? results.data?.items[0].id : undefined)
  const info = useData<Detail>(
    id
      ? '/padrones/' + id + (ide ? '?datos=ide' : '?actividad=' + encodeURIComponent(activity))
      : '',
    loading,
  )
  const data = point || results.data
  const problem = error || catalog.error || info.error || results.error
  useEffect(() => {
    if (catalog.data) {
      const items = catalog.data.items
      show(muestra ? [...items, geositiosMinas, puertasMinas] : items)
    }
  }, [catalog.data, muestra])
  useEffect(() => {
    const back = () => {
      setRoute(read())
      expand(false)
      collapse(false)
      setActivity('')
    }
    const out = () => {
      if (location.pathname === '/admin/dashboard') {
        location.replace(adminLogin)
        return
      }
      setUser(null)
      expire(true)
      open('login')
    }
    window.addEventListener('popstate', back)
    window.addEventListener('expired', out)
    const ctl = new AbortController()
    api<Session>('/sesion', 'GET', undefined, ctl.signal)
      .then((v) => {
        if (!v.usuario && location.pathname === '/admin/dashboard') location.replace(adminLogin)
        else setUser(v.usuario)
      })
      .catch(() => {})
    return () => {
      ctl.abort()
      window.removeEventListener('popstate', back)
      window.removeEventListener('expired', out)
    }
  }, [])
  useEffect(() => {
    if (panel.current) panel.current.scrollTop = 0
  }, [route])
  function cambiarCapa(capa: Layer) {
    if (capa.tipo === 'imagen')
      setOrtofoto((actual) => ({
        ...capa,
        opacidad: !actual.visible && capa.visible && !capa.opacidad ? 1 : capa.opacidad,
      }))
    else show((prev) => prev.map((l) => (l.id === capa.id ? capa : l)))
  }
  function go(next: State) {
    history.pushState(
      next,
      '',
      next.gestion && user?.roles.includes('admin') && !ide ? '/admin/dashboard' : ruta(next),
    )
    setRoute(next)
    collapse(false)
    expand(false)
    warn('')
    setActivity('')
  }
  function select(r: Results) {
    if (document.fullscreenElement) void document.exitFullscreen()
    if (r.total === 1) go({ id: r.items[0].id, query: directo ? undefined : query })
    else go({ point: r })
  }
  function enter(start = false) {
    const action = () => go({ ...route, gestion: true, start })
    if (!user) {
      afterLogin.current = action
      open('login')
    } else action()
  }
  const map = () => {
    go({ ...route, gestion: false, start: false })
    if (route.gestion) reload((n) => n + 1)
  }
  const gestion = route.gestion && user

  const theme = {
    ...webLightTheme,
    fontFamilyBase: '"Inter Variable",sans-serif',
    colorCompoundBrandBackground: '#175ed7',
    colorCompoundBrandBackgroundHover: '#134ead',
    colorCompoundBrandBackgroundPressed: '#124695',
  }
  const close = () => {
    open(null)
    expire(false)
    afterLogin.current = () => {}
    if (location.pathname === '/verificar') history.replaceState(route, '', '/')
  }
  return (
    <FluentProvider theme={theme} className="shell">
      <header className="top">
        {marcasOriginales ? (
          <div className="marcas">
            <button className="marca-visor" onClick={() => go({})}>
              <img src={visorUrbano} alt="Visor Urbano" width="107" height="48" />
              <span>Lavalleja</span>
            </button>
            <button
              className="marca-bloomberg"
              onClick={() => open('about')}
              title="Apoyo al proyecto original de Guadalajara · Ver créditos"
              aria-haspopup="dialog"
            >
              <img src={bloomberg} alt="Bloomberg Philanthropies" width="120" height="37" />
            </button>
          </div>
        ) : (
          <button className="brand" onClick={() => go({})}>
            <img src="/marca.svg" alt="" width="44" height="44" />
            <span>
              Visor Urbano<small>Lavalleja</small>
            </span>
          </button>
        )}
        <nav>
          <button aria-current={!gestion ? 'page' : undefined} onClick={map}>
            <MapIcon />
            Mapa
          </button>
          <button
            aria-current={gestion ? 'page' : undefined}
            onClick={() => (user ? enter() : open('procedures'))}
          >
            <Files />
            Trámites
          </button>
          <button onClick={() => open('verify')}>
            <ShieldCheck />
            Verificar<span className="long"> documento</span>
          </button>
        </nav>
        <div className="top-actions">
          <button className="help" title="Ayuda" onClick={() => open('help')}>
            <CircleHelp />
            <span>Ayuda</span>
          </button>
          {user ? (
            <>
              <button className="account" aria-label={user.nombre} onClick={() => enter()}>
                <UserRound />
                <span>{user.nombre}</span>
              </button>
              <button
                className="icon"
                title="Cerrar sesión"
                onClick={async () => {
                  try {
                    await api('/sesion', 'DELETE')
                    if (user.roles.includes('admin')) {
                      location.replace(adminLogin)
                      return
                    }
                    setUser(null)
                    go({})
                  } catch (e) {
                    warn(message(e))
                  }
                }}
              >
                <LogOut />
              </button>
            </>
          ) : (
            <button className="primary login" onClick={() => enter()}>
              <UserRound />
              Ingresar
            </button>
          )}
        </div>
      </header>
      {gestion ? (
        <Suspense fallback={<Spinner label="Cargando gestión" />}>
          <Gestion
            key={user.id + '-' + (route.start ? info.data?.id : 0)}
            user={user}
            padron={route.start ? info.data || null : null}
            volver={map}
          />
        </Suspense>
      ) : (
        <main
          className={
            'workspace' +
            (ide ? ' muestra' : '') +
            (collapsed ? ' collapsed' : '') +
            (expanded ? ' expanded' : '') +
            (id || data ? ' has-results' : '')
          }
        >
          <aside aria-label="Consulta de padrones">
            <button
              className="fold"
              title={collapsed ? 'Abrir buscador' : 'Ocultar panel'}
              aria-expanded={!collapsed}
              aria-controls={consulta}
              onClick={() => collapse(!collapsed)}
            >
              <ChevronLeft />
            </button>
            <div className="handle" inert={collapsed}>
              <button
                onClick={() => expand(!expanded)}
                aria-controls={consulta}
                aria-expanded={expanded}
                aria-label={expanded ? 'Reducir panel' : 'Expandir panel'}
              >
                <ChevronUp />
              </button>
            </div>
            <div className="scrollpanel" id={consulta} ref={panel} inert={collapsed}>
              {!ide && !id && !data && catalog.data?.muestra_minas && <AbrirMinas />}
              {problem && (
                <div className="error" role="alert">
                  {problem}{' '}
                  <button
                    className="link"
                    onClick={() => {
                      warn('')
                      reload(loading + 1)
                    }}
                  >
                    Reintentar
                  </button>
                </div>
              )}
              {ide && !muestra ? (
                !problem &&
                (catalog.data ? (
                  <p className="error">Muestra de Minas sin publicar.</p>
                ) : (
                  <Spinner label="Cargando Minas" />
                ))
              ) : id ? (
                <>
                  {info.data ? (
                    <Ficha
                      d={info.data}
                      start={() => enter(true)}
                      back={() => go(directo ? {} : { query, point })}
                      activity={setActivity}
                    />
                  ) : info.error ? (
                    <button className="back link" onClick={() => go(directo ? {} : { query })}>
                      Volver a la búsqueda
                    </button>
                  ) : (
                    <Spinner label="Consultando padrón" />
                  )}
                </>
              ) : (
                <>
                  {data && (
                    <Matches
                      data={data}
                      close={() => go({})}
                      choose={(id) => go({ ...route, id })}
                      page={(pagina) => go({ query: { ...(query || empty), pagina } })}
                    />
                  )}
                  {query && !data && !problem && <Spinner label="Buscando" />}
                  {muestra ? (
                    <BuscarMinas
                      key={JSON.stringify(query)}
                      initial={query?.q || ''}
                      buscar={(q) => go({ query: { ...empty, q } })}
                    />
                  ) : (
                    <SearchForm
                      key={JSON.stringify(query)}
                      initial={query || empty}
                      locales={catalog.data?.localidades || []}
                      search={(query) => go({ query })}
                      demo={!!catalog.data?.ensayo}
                    />
                  )}
                  {!catalog.data && !problem ? (
                    <Spinner label="Cargando capas" />
                  ) : (
                    <LayerPicker
                      layers={fotoDisponible ? [ortofoto, ...layers] : layers}
                      zoom={zoom}
                      change={cambiarCapa}
                    />
                  )}
                  {muestra ? (
                    <div className="nota-minas">
                      <p>
                        Seleccioná un padrón para ver su ficha o iniciar un trámite de prueba.
                        Cobertura de 3,05 km².
                      </p>
                      <FuentesMinas />
                    </div>
                  ) : (
                    <Hint />
                  )}
                </>
              )}
            </div>
            <footer inert={collapsed}>
              <button onClick={() => open('about')}>
                <Info />
                Acerca de y créditos
              </button>
              {ide ? <VolverEnsayo /> : catalog.data?.ensayo && <Trial />}
            </footer>
          </aside>
          <MapView
            ide={ide}
            ortofoto={fotoDisponible ? ortofoto : undefined}
            cambiarCapa={cambiarCapa}
            layers={layers}
            zoomChanged={setZoom}
            detail={info.data}
            onResults={select}
          />
        </main>
      )}
      {modal && (
        <Modal close={close} title={titles[modal]}>
          {modal === 'procedures' ? (
            <Procedures padron={info.data?.numero} enter={() => enter(!!info.data)} />
          ) : modal === 'login' ? (
            <Login
              expired={expired}
              done={(u) => {
                setUser(u)
                afterLogin.current()
                close()
              }}
            />
          ) : modal === 'about' ? (
            <About muestra={!!catalog.data?.muestra_minas} />
          ) : modal === 'verify' ? (
            <Verify />
          ) : (
            <Help ide={ide} ideDisponible={!!catalog.data?.muestra_minas} />
          )}
        </Modal>
      )}
    </FluentProvider>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
