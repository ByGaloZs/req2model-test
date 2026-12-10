import { Link } from 'react-router-dom'
import { api, useCarga } from '../api.js'
import { avisoDeCorridas, SelectorDeCorrida, useCorridaElegida } from '../corridas.jsx'
import { ConCodigo } from '../texto.jsx'

const VEREDICTOS = { cumple: 'Cumple', falla: 'Falla', sin_prueba: 'Sin prueba' }
const METRICAS = [
  ['cumple', 'Cumplen'],
  ['falla', 'Fallan'],
  ['sin_prueba', 'Sin prueba'],
  ['con_prueba', 'Con prueba'],
]

const porcentaje = (p) => `${String(p).replace('.', ',').replace(/,0$/, '')} %`

// El informe y, para el texto de cada requisito, el detalle de la corrida.
async function cargar(corrida) {
  const detalle = await api.corrida(corrida)
  // Los errores inyectados son un añadido: si no se pueden leer, el informe se muestra igual.
  const errores = await api.errores(corrida).catch(() => null)
  try {
    return { detalle, informe: await api.informe(corrida), errores }
  } catch (e) {
    // 404: la corrida existe pero todavía no se ha ejecutado.
    if (e.estado === 404) return { detalle, informe: null, errores }
    throw e
  }
}

// --- Errores inyectados (cambio errores-en-la-web) ------------------------------------
const DETECCION = { detectado: 'Detectado', no_detectado: 'No detectado', sin_ejecutar: 'Sin ejecutar' }
// El color de cada fila: detectar un error es el resultado bueno.
const COLOR_DETECCION = { detectado: 'cumple', no_detectado: 'falla', sin_ejecutar: 'sin_prueba' }

function ErroresInyectados({ corrida, deteccion }) {
  const ejecutados = deteccion.errores.filter((e) => e.estado !== 'sin_ejecutar')
  const sinEjecutar = deteccion.errores.length - ejecutados.length
  const enResultado = (prueba) =>
    `/resultado?corrida=${encodeURIComponent(corrida)}&prueba=${encodeURIComponent(prueba)}`
  return (
    <section className="errores-inyectados" aria-labelledby="titulo-errores">
      <h2 id="titulo-errores">Errores inyectados</h2>
      <p className="explicacion">
        Las mismas pruebas, ejecutadas contra versiones del enchufe con un error cada una. Un error queda
        detectado si alguna prueba que pasa con el enchufe correcto falla con el error.
      </p>
      {ejecutados.length ? (
        <>
          <p className="total-detectados">
            Detecta <strong>{deteccion.detectados}</strong> de {ejecutados.length}{' '}
            {ejecutados.length === 1 ? 'error ejecutado' : 'errores ejecutados'}
            {sinEjecutar > 0 && (
              <small>
                {' '}
                · {sinEjecutar} sin ejecutar con esta corrida
              </small>
            )}
          </p>
          <table className="bloque tabla-informe tabla-errores">
            <thead>
              <tr>
                <th scope="col">Error</th>
                <th scope="col">Requisito que rompe</th>
                <th scope="col">Resultado</th>
                <th scope="col">Pruebas que lo detectan</th>
              </tr>
            </thead>
            <tbody>
              {ejecutados.map((e) => (
                <tr key={e.id} className={COLOR_DETECCION[e.estado]}>
                  <th scope="row">
                    <span className="id-requisito">{e.id}</span>
                    <p className="texto-requisito">
                      <ConCodigo texto={e.comportamiento} />
                    </p>
                  </th>
                  <td>
                    <ConCodigo texto={e.requisito} />
                  </td>
                  <td>
                    <span className={`veredicto ${COLOR_DETECCION[e.estado]}`}>{DETECCION[e.estado]}</span>
                  </td>
                  <td>
                    {e.pruebas.length ? (
                      e.pruebas.map((prueba) => (
                        <Link key={prueba} className="prueba" to={enResultado(prueba.split('[')[0])}>
                          <code>{prueba}</code>
                        </Link>
                      ))
                    ) : (
                      <span className="sin-traza">Ninguna prueba lo nota</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <p className="aviso">Esta corrida todavía no se ha ejecutado contra ningún enchufe con errores.</p>
      )}
    </section>
  )
}

// Un segmento por requisito, del color de su veredicto; cada uno lleva a su fila de la tabla.
// Es un resumen visual: la misma información está en las métricas y en la tabla.
function Cinta({ requisitos }) {
  return (
    <>
      <div className="cinta" aria-hidden="true">
        {requisitos.map((r) => (
          <a
            key={r.id}
            href={`#${r.id}`}
            tabIndex={-1}
            className={r.veredicto}
            title={`${r.id}: ${VEREDICTOS[r.veredicto] ?? r.veredicto}`}
          />
        ))}
      </div>
      <div className="cinta-numeros" aria-hidden="true">
        {requisitos.map((r) => (
          <span key={r.id}>{r.id.replace(/^\D+0*/, '')}</span>
        ))}
      </div>
    </>
  )
}

function Cobertura({ cobertura }) {
  return (
    <dl className="metricas" aria-label="Cobertura de la corrida">
      <div className="total">
        <dt>Requisitos</dt>
        <dd>{cobertura.requisitos}</dd>
      </div>
      {METRICAS.map(([clave, nombre]) => (
        <div key={clave} className={clave}>
          <dt>{nombre}</dt>
          <dd>
            {cobertura[clave].numero} <small>({porcentaje(cobertura[clave].porcentaje)})</small>
          </dd>
        </div>
      ))}
    </dl>
  )
}

function Tabla({ corrida, informe, requisitos }) {
  const texto = Object.fromEntries(requisitos.map((r) => [r.id, r.texto]))
  const enResultado = (clave, valor) =>
    `/resultado?corrida=${encodeURIComponent(corrida)}&${clave}=${encodeURIComponent(valor)}`
  return (
    <table className="bloque tabla-informe">
      <caption>Veredicto de cada requisito contra el dispositivo simulado correcto</caption>
      <thead>
        <tr>
          <th scope="col">Requisito</th>
          <th scope="col">Veredicto</th>
          <th scope="col">Elemento del modelo</th>
          <th scope="col">Pruebas</th>
        </tr>
      </thead>
      <tbody>
        {informe.requisitos.map((r) => (
          <tr key={r.id} id={r.id} className={r.veredicto}>
            <th scope="row">
              <span className="id-requisito">{r.id}</span>
              {texto[r.id] && <p className="texto-requisito">{texto[r.id]}</p>}
            </th>
            <td>
              <span className={`veredicto ${r.veredicto}`}>{VEREDICTOS[r.veredicto] ?? r.veredicto}</span>
            </td>
            <td>
              {r.elemento_modelo ? (
                <Link to={enResultado('modelo', r.elemento_modelo)}>
                  <code>{r.elemento_modelo}</code>
                </Link>
              ) : (
                <span className="sin-traza">Sin elemento trazado</span>
              )}
            </td>
            <td>
              {r.pruebas.length
                ? r.pruebas.map((prueba) => (
                    <Link key={prueba} className="prueba" to={enResultado('prueba', prueba.split('[')[0])}>
                      <code>{prueba}</code>
                    </Link>
                  ))
                : <span className="sin-traza">Sin prueba</span>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function InformeDeCorrida({ corrida }) {
  const { cargando, datos, error } = useCarga(() => cargar(corrida), corrida)
  if (cargando) return <p>Cargando el informe…</p>
  if (error) return <p className="aviso error">{error.message}</p>
  const { detalle, informe, errores } = datos
  if (informe === null)
    return (
      <p className="aviso">
        Esta corrida todavía no se ha ejecutado, así que no tiene informe.{' '}
        <Link to="/">Ejecútala desde «Subir requisitos»</Link>.
      </p>
    )
  return (
    <>
      <p className="ficha">
        Dispositivo <strong>{detalle.meta.dispositivo}</strong>, rama <strong>{detalle.meta.rama}</strong>. El
        veredicto sale de ejecutar las pruebas, no de la IA.
      </p>
      <Cinta requisitos={informe.requisitos} />
      <Cobertura cobertura={informe.cobertura} />
      <Tabla corrida={corrida} informe={informe} requisitos={detalle.requisitos} />
      {informe.pruebas_sin_requisito?.length > 0 && (
        <p className="aviso prueba-suelta">
          Pruebas que no dicen qué requisito verifican y no cuentan para ningún veredicto:{' '}
          {informe.pruebas_sin_requisito.map((prueba) => (
            <code key={prueba} className="prueba">
              {prueba}
            </code>
          ))}
        </p>
      )}
      {errores?.errores.length > 0 && <ErroresInyectados corrida={corrida} deteccion={errores} />}
    </>
  )
}

export default function Informe() {
  const corridas = useCorridaElegida()
  return (
    <section>
      <h1>Informe</h1>
      {avisoDeCorridas(corridas) ?? <SelectorDeCorrida {...corridas} />}
      {corridas.elegida && <InformeDeCorrida corrida={corridas.elegida} />}
    </section>
  )
}
