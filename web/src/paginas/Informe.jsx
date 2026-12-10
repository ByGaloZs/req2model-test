import { Link } from 'react-router-dom'
import { api, useCarga } from '../api.js'
import { avisoDeCorridas, SelectorDeCorrida, useCorridaElegida } from '../corridas.jsx'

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
  try {
    return { detalle, informe: await api.informe(corrida) }
  } catch (e) {
    // 404: la corrida existe pero todavía no se ha ejecutado.
    if (e.estado === 404) return { detalle, informe: null }
    throw e
  }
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
  const { detalle, informe } = datos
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
