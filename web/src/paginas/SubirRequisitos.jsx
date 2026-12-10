import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ajustes, api, useCarga } from '../api.js'
import { ConCodigo } from '../texto.jsx'

const PASOS = {
  transformacion: 'transformación',
  ejecucion: 'ejecución de las pruebas',
  informe: 'informe',
}

const esperar = (ms) => new Promise((resolver) => setTimeout(resolver, ms))

function textoDelEstado({ estado, paso, mensaje }) {
  if (estado === 'en_curso' && paso === 'espera') return 'En espera: otra corrida usa el enchufe simulado'
  if (estado === 'en_curso') {
    const numero = Object.keys(PASOS).indexOf(paso) + 1
    return numero ? `En curso (${numero} de 3): ${PASOS[paso]}` : 'En curso'
  }
  if (estado === 'terminado') return 'Terminado'
  if (estado === 'error') return `Error: ${mensaje ?? 'la ejecución ha fallado'}`
  return 'Sin ejecutar'
}

// El caso principal (el enchufe) va primero; el resto conserva el orden en que llega.
const CASO_PRINCIPAL = 'enchufe'
const principalPrimero = (dispositivos) =>
  [...dispositivos].sort((a, b) => (b.dispositivo === CASO_PRINCIPAL) - (a.dispositivo === CASO_PRINCIPAL))

// Dentro de cada dispositivo, primero las corridas de la herramienta y después las de la
// referencia; dentro de cada rama se conserva el orden en que llegan.
const RAMAS = ['herramienta', 'referencia']
const posicionDeRama = (rama) => (RAMAS.includes(rama) ? RAMAS.indexOf(rama) : RAMAS.length)
const porRama = (corridas) => [...corridas].sort((a, b) => posicionDeRama(a.rama) - posicionDeRama(b.rama))

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']

// «2026-12-07T17:48:37+01:00» → «7 dic 2026, 17:48», con la hora tal como se guardó.
export function fechaLegible(fecha) {
  const partes = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2})/.exec(fecha ?? '')
  if (!partes) return fecha
  const [, anio, mes, dia, hora] = partes
  return `${Number(dia)} ${MESES[Number(mes) - 1]} ${anio}, ${hora}`
}

// Tres tramos, uno por paso: hechos, el que está en marcha y los que faltan.
function Tramos({ estado, paso }) {
  const actual = estado === 'en_curso' ? Object.keys(PASOS).indexOf(paso) : -1
  return (
    <span className="tramos" aria-hidden="true">
      {Object.keys(PASOS).map((p, n) => (
        <i key={p} className={actual < 0 ? undefined : n < actual ? 'hecho' : n === actual ? 'ahora' : undefined} />
      ))}
    </span>
  )
}

// Lo que pasó al ejecutar con el enchufe con error de la demo (cambio errores-en-la-web).
function textoConError(conError) {
  const { variante, estado, paso, mensaje, deteccion } = conError
  if (estado === 'en_curso') return paso === 'espera' ? `Con ${variante}: en espera` : `Con ${variante}: ejecutando…`
  if (estado === 'error') return `Con ${variante}: error: ${mensaje ?? 'la ejecución ha fallado'}`
  if (deteccion === 'detectado') return `Con ${variante}: lo detecta`
  if (deteccion === 'no_detectado') return `Con ${variante}: no lo detecta`
  return null
}

function Corrida({ corrida, estado, alEjecutar, conError }) {
  const enlace = `?corrida=${encodeURIComponent(corrida.corrida)}`
  return (
    <tr>
      <th scope="row">
        <code>{corrida.corrida}</code>
      </th>
      <td className="rama">{corrida.rama}</td>
      <td className="fecha">{fechaLegible(corrida.fecha)}</td>
      <td role="status" className={`progreso ${estado.estado}`}>
        <Tramos {...estado} />
        {textoDelEstado(estado)}
        {conError && textoConError(conError) && (
          <span className={`con-error ${conError.estado === 'en_curso' ? 'en_curso' : (conError.deteccion ?? conError.estado)}`}>
            {textoConError(conError)}
          </span>
        )}
      </td>
      <td className="acciones">
        <span className="botones">
          <button type="button" onClick={alEjecutar} disabled={estado.estado === 'en_curso'}>
            Ejecutar
          </button>
          {conError && (
          <button
            type="button"
            className="secundario"
            onClick={conError.alEjecutar}
            disabled={estado.estado !== 'terminado' || conError.estado === 'en_curso'}
            title={estado.estado === 'terminado' ? undefined : 'Ejecútala antes con el enchufe correcto'}
          >
            Ejecutar con {conError.variante}
          </button>
          )}
        </span>
        <span className="enlaces">
          <Link to={`/resultado${enlace}`}>Ver resultado</Link>
          <Link to={`/prompts${enlace}`}>Ver prompts</Link>
          {estado.estado === 'terminado' && <Link to={`/informe${enlace}`}>Ver informe</Link>}
        </span>
      </td>
    </tr>
  )
}

function TablaDeCorridas({ corridas, lanzadas, ejecutar, conErrorDe }) {
  return (
    <table className="corridas">
      <thead>
        <tr>
          <th scope="col">Corrida</th>
          <th scope="col">Rama</th>
          <th scope="col">Fecha</th>
          <th scope="col">Estado</th>
          <th scope="col">Acciones</th>
        </tr>
      </thead>
      <tbody>
        {corridas.map((c) => (
          <Corrida
            key={c.corrida}
            corrida={c}
            estado={lanzadas[c.corrida] ?? { estado: c.tiene_informe ? 'terminado' : 'sin_ejecutar' }}
            alEjecutar={() => ejecutar(c.corrida)}
            conError={conErrorDe?.(c)}
          />
        ))}
      </tbody>
    </table>
  )
}

// --- Demo en vivo (cambio demo-en-vivo) ---------------------------------------------
// La demo genera y ejecuta corridas del caso principal en demo/, fuera de salidas/.

const NOMBRE_RAMA = { herramienta: 'la herramienta', referencia: 'la IA directa' }

// Segundos desde `desde` (ISO) hasta `ahora` (ms), como «1:05».
export function transcurrido(desde, ahora) {
  const segundos = Math.max(0, Math.floor((ahora - Date.parse(desde)) / 1000))
  if (Number.isNaN(segundos)) return ''
  return `${Math.floor(segundos / 60)}:${String(segundos % 60).padStart(2, '0')}`
}

function textoDeGeneracion(generacion, ahora) {
  if (generacion.estado === 'en_curso')
    return `Generando… ${generacion.inicio ? transcurrido(generacion.inicio, ahora) : ''}`.trim()
  if (generacion.estado === 'terminado') return `Generada: ${generacion.corrida}`
  if (generacion.estado === 'error') return `Error: ${generacion.mensaje ?? 'la generación ha fallado'}`
  return ''
}

function Demo({ lanzadas, ejecutar, olvidar }) {
  const [demo, setDemo] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [generaciones, setGeneraciones] = useState({})
  const [ahora, setAhora] = useState(() => Date.now())
  const [reiniciando, setReiniciando] = useState(false)
  // Ejecuciones con el enchufe con error lanzadas desde aquí, por corrida.
  const [conErrores, setConErrores] = useState({})
  const montado = useRef(true)

  const anotar = (rama, estado) => montado.current && setGeneraciones((antes) => ({ ...antes, [rama]: estado }))
  const anotarConError = (corrida, estado) =>
    montado.current && setConErrores((antes) => ({ ...antes, [corrida]: estado }))

  async function ejecutarConError(corrida, variante) {
    anotarConError(corrida, { estado: 'en_curso', paso: 'ejecucion' })
    try {
      let estado
      try {
        estado = await api.ejecutar(corrida, variante)
      } catch (e) {
        if (e.estado !== 409) throw e
        estado = await api.estado(corrida, variante)
      }
      anotarConError(corrida, estado)
      while (estado.estado === 'en_curso' && montado.current) {
        await esperar(ajustes.intervaloMs)
        estado = await api.estado(corrida, variante)
        anotarConError(corrida, estado)
      }
      // La detección la calcula el backend: se vuelve a pedir la demo para leerla.
      if (estado.estado === 'terminado') {
        await recargar()
        anotarConError(corrida, null)
      }
    } catch (e) {
      anotarConError(corrida, { estado: 'error', mensaje: e.message })
    }
  }

  async function recargar() {
    try {
      const datos = await api.demo()
      if (montado.current) {
        setDemo(datos)
        setAviso(null)
      }
    } catch (e) {
      if (montado.current) setAviso(e.message)
    }
  }

  async function seguir(rama, estado) {
    anotar(rama, estado)
    while (estado.estado === 'en_curso' && montado.current) {
      await esperar(ajustes.intervaloMs)
      estado = await api.estadoGeneracion(CASO_PRINCIPAL, rama)
      anotar(rama, estado)
    }
    if (estado.estado === 'terminado') await recargar()
  }

  async function generar(rama) {
    anotar(rama, { estado: 'en_curso', inicio: new Date().toISOString() })
    try {
      let estado
      try {
        estado = await api.generar(CASO_PRINCIPAL, rama)
      } catch (e) {
        // 409: ya se estaba generando (desde otra pestaña); se sigue su progreso.
        if (e.estado !== 409) throw e
        estado = await api.estadoGeneracion(CASO_PRINCIPAL, rama)
      }
      await seguir(rama, estado)
    } catch (e) {
      anotar(rama, { estado: 'error', mensaje: e.message })
    }
  }

  useEffect(() => {
    montado.current = true
    recargar()
    // Si se recarga la página a mitad de una generación, se retoma su progreso.
    for (const rama of RAMAS)
      api.estadoGeneracion(CASO_PRINCIPAL, rama).then(
        (estado) => estado.estado === 'en_curso' && seguir(rama, estado),
        () => {},
      )
    return () => {
      montado.current = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const generando = RAMAS.some((rama) => generaciones[rama]?.estado === 'en_curso')
  // El reloj de la generación avanza cada segundo mientras dura.
  useEffect(() => {
    if (!generando) return undefined
    const reloj = setInterval(() => setAhora(Date.now()), 1000)
    return () => clearInterval(reloj)
  }, [generando])

  const corridas = porRama(demo?.corridas ?? [])
  const ids = corridas.map((c) => c.corrida)
  const ejecutando = ids.some(
    (id) => lanzadas[id]?.estado === 'en_curso' || conErrores[id]?.estado === 'en_curso',
  )
  const conError = demo?.enchufe_con_error
  const conErrorDe = conError
    ? (c) => ({
        variante: conError.id,
        ...(conErrores[c.corrida] ?? { estado: 'sin_ejecutar' }),
        deteccion: conErrores[c.corrida] ? null : c.con_error,
        alEjecutar: () => ejecutarConError(c.corrida, conError.id),
      })
    : undefined

  async function reiniciar() {
    const seguro = window.confirm(
      'Se borrarán todas las corridas de la demo y sus resultados. ¿Reiniciar la demo?',
    )
    if (!seguro) return
    setReiniciando(true)
    try {
      await api.reiniciarDemo()
      olvidar(ids)
      setGeneraciones({})
      setConErrores({})
      await recargar()
    } catch (e) {
      setAviso(e.message)
    } finally {
      if (montado.current) setReiniciando(false)
    }
  }

  return (
    <section className="bloque demo" aria-label="Demo en vivo">
      <h2>
        <span className="estereotipo" aria-hidden="true">
          «demo»
        </span>
        Demo en vivo
        <small> · {CASO_PRINCIPAL}</small>
      </h2>
      <div className="demo-cuerpo">
        {demo && (
          <div className="generadores">
            {RAMAS.map((rama) => {
              const generacion = generaciones[rama] ?? { estado: 'sin_generar' }
              return (
                <div key={rama} className="generador">
                  <button
                    type="button"
                    onClick={() => generar(rama)}
                    disabled={!demo.generacion_disponible || generacion.estado === 'en_curso' || reiniciando}
                  >
                    Generar con {NOMBRE_RAMA[rama]}
                  </button>
                  <span role="status" className={`generacion ${generacion.estado}`}>
                    {textoDeGeneracion(generacion, ahora)}
                  </span>
                </div>
              )
            })}
          </div>
        )}
        {demo && !demo.generacion_disponible && <p className="aviso">{demo.motivo}</p>}
        {conError && (
          <p className="enchufe-con-error">
            <strong>Enchufe con error: {conError.id}.</strong> <ConCodigo texto={conError.comportamiento} /> Rompe{' '}
            <ConCodigo texto={conError.requisito} />. Ejecuta cada corrida primero con el enchufe correcto y después
            con el error: si alguna prueba que pasaba ahora falla, la corrida lo detecta.
          </p>
        )}
        {aviso && <p className="aviso error">{aviso}</p>}
      </div>
      {!demo && !aviso && <p className="aviso">Cargando la demo…</p>}
      {demo &&
        (corridas.length ? (
          <TablaDeCorridas corridas={corridas} lanzadas={lanzadas} ejecutar={ejecutar} conErrorDe={conErrorDe} />
        ) : (
          <p className="aviso">Todavía no hay corridas en la demo. Pulsa «Generar» para crear una.</p>
        ))}
      {demo && (
        <div className="pie-demo">
          <button type="button" className="secundario" onClick={reiniciar} disabled={generando || ejecutando || reiniciando}>
            Reiniciar demo
          </button>
        </div>
      )}
    </section>
  )
}

export default function SubirRequisitos() {
  const { cargando, datos, error } = useCarga(
    async () => ({ dispositivos: await api.dispositivos(), corridas: await api.corridas() }),
    'inicio',
  )
  // Estado de las corridas lanzadas desde esta pantalla; el resto sale de `tiene_informe`.
  const [lanzadas, setLanzadas] = useState({})
  const montado = useRef(true)
  useEffect(() => {
    montado.current = true
    return () => {
      montado.current = false
    }
  }, [])

  const anotar = (corrida, estado) => montado.current && setLanzadas((antes) => ({ ...antes, [corrida]: estado }))
  const olvidar = (corridas) =>
    setLanzadas((antes) => Object.fromEntries(Object.entries(antes).filter(([c]) => !corridas.includes(c))))

  async function ejecutar(corrida) {
    anotar(corrida, { estado: 'en_curso', paso: 'transformacion' })
    try {
      let estado
      try {
        estado = await api.ejecutar(corrida)
      } catch (e) {
        // 409: ya estaba en curso (lanzada desde otra pestaña); se sigue su progreso.
        if (e.estado !== 409) throw e
        estado = await api.estado(corrida)
      }
      anotar(corrida, estado)
      while (estado.estado === 'en_curso' && montado.current) {
        await esperar(ajustes.intervaloMs)
        estado = await api.estado(corrida)
        anotar(corrida, estado)
      }
    } catch (e) {
      anotar(corrida, { estado: 'error', mensaje: e.message })
    }
  }

  const corridas = datos?.corridas ?? []
  // Los dispositivos de entradas/ y, por si acaso, los de corridas cuya entrada ya no está.
  const dispositivos = [...(datos?.dispositivos ?? [])]
  for (const c of corridas)
    if (!dispositivos.some((d) => d.dispositivo === c.dispositivo))
      dispositivos.push({ dispositivo: c.dispositivo, requisitos: null })
  const ordenados = principalPrimero(dispositivos)

  return (
    <section>
      <h1>Subir requisitos</h1>
      <p className="entradilla">
        Los requisitos y el contexto de cada dispositivo están en la carpeta <code>entradas/</code> del
        repositorio. Las corridas de la evaluación se generan con la orden{' '}
        <code>python -m req2model.generacion</code>, que necesita credenciales de Copilot. Aquí se ejecutan
        sin credenciales: se transforman, se ejecutan sus pruebas contra el dispositivo simulado y se genera
        su informe. La demo genera en vivo si el backend tiene credenciales.
      </p>
      <Demo lanzadas={lanzadas} ejecutar={ejecutar} olvidar={olvidar} />
      {cargando && <p>Cargando los dispositivos…</p>}
      {error && <p className="aviso error">{error.message}</p>}
      {datos && !dispositivos.length && (
        <p className="aviso">
          No hay ningún dispositivo en <code>entradas/</code> ni corridas en <code>salidas/</code>.
        </p>
      )}
      {ordenados.map((d) => {
        const suyas = porRama(corridas.filter((c) => c.dispositivo === d.dispositivo))
        return (
          <section key={d.dispositivo} className="bloque dispositivo" aria-label={`Dispositivo ${d.dispositivo}`}>
            <h2>
              <span className="estereotipo" aria-hidden="true">
                «dispositivo»
              </span>
              {d.dispositivo}
              {d.requisitos !== null && <small> · {d.requisitos} requisitos</small>}
            </h2>
            {suyas.length ? (
              <TablaDeCorridas corridas={suyas} lanzadas={lanzadas} ejecutar={ejecutar} />
            ) : (
              <p className="aviso">Este dispositivo todavía no tiene corridas guardadas.</p>
            )}
          </section>
        )
      })}
    </section>
  )
}
