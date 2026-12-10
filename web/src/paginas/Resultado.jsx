import { Link, useSearchParams } from 'react-router-dom'
import { api, useCarga } from '../api.js'
import Codigo from '../Codigo.jsx'
import { avisoDeCorridas, SelectorDeCorrida, useCorridaElegida } from '../corridas.jsx'

const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`

function Validacion({ meta, validacion }) {
  if (validacion === null)
    return <p>Esta corrida es de la referencia (IA directa): no pasa por la validación.</p>
  return (
    <>
      <p className={meta.valida ? 'aviso ok' : 'aviso error'}>
        {meta.valida ? 'Válida' : 'No válida'} tras {plural(meta.intentos, 'intento', 'intentos')}.
      </p>
      <ol className="intentos">
        {validacion.map((intento) => (
          <li key={intento.intento} className={intento.errores.length ? 'con-errores' : 'valido'}>
            <strong>Intento {intento.intento}:</strong>{' '}
            {intento.errores.length ? plural(intento.errores.length, 'error', 'errores') : 'válido, sin errores'}
            {intento.errores.length > 0 && (
              <table>
                <thead>
                  <tr>
                    <th scope="col">Código</th>
                    <th scope="col">Dónde</th>
                    <th scope="col">Mensaje</th>
                  </tr>
                </thead>
                <tbody>
                  {intento.errores.map((e, n) => (
                    <tr key={n}>
                      <td>
                        <code>{e.codigo}</code>
                      </td>
                      <td>
                        <code>{e.ruta || '—'}</code>
                      </td>
                      <td>{e.mensaje}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </li>
        ))}
      </ol>
    </>
  )
}

function Detalle({ corrida, modelo, prueba }) {
  const { cargando, datos, error } = useCarga(() => api.corrida(corrida), corrida)
  if (cargando) return <p>Cargando la corrida…</p>
  if (error) return <p className="aviso error">{error.message}</p>
  return (
    <>
      <p className="ficha">
        Dispositivo <strong>{datos.meta.dispositivo}</strong>, rama <strong>{datos.meta.rama}</strong>.{' '}
        {datos.tiene_informe ? (
          <Link to={`/informe?corrida=${encodeURIComponent(corrida)}`}>Ver el informe de esta corrida</Link>
        ) : (
          'Todavía no se ha ejecutado.'
        )}
      </p>

      <h2>Validación</h2>
      <Validacion meta={datos.meta} validacion={datos.validacion} />

      <div className="paneles">
        <section className="bloque panel">
          <h2>
            Modelo SysML v2 <code>modelo.sysml</code>
          </h2>
          {datos.modelo === null ? (
            <p className="aviso">Esta corrida todavía no tiene modelo: falta la transformación.</p>
          ) : (
            <Codigo texto={datos.modelo} etiqueta="Modelo SysML v2" resaltar={modelo} />
          )}
        </section>

        {datos.pruebas.length === 0 && (
          <section className="bloque panel">
            <h2>Pruebas pytest</h2>
            <p className="aviso">Esta corrida todavía no tiene pruebas: falta la transformación.</p>
          </section>
        )}
        {datos.pruebas.map((archivo) => (
          <section key={archivo.archivo} className="bloque panel">
            <h2>
              Pruebas pytest <code>pruebas/{archivo.archivo}</code>
            </h2>
            <Codigo texto={archivo.contenido} etiqueta={`Pruebas ${archivo.archivo}`} resaltar={prueba} />
          </section>
        ))}
      </div>
    </>
  )
}

export default function Resultado() {
  const corridas = useCorridaElegida()
  const [parametros] = useSearchParams()
  return (
    <section>
      <h1>Resultado</h1>
      {avisoDeCorridas(corridas) ?? <SelectorDeCorrida {...corridas} />}
      {corridas.elegida && (
        <Detalle
          corrida={corridas.elegida}
          modelo={parametros.get('modelo')}
          prueba={parametros.get('prueba')}
        />
      )}
    </section>
  )
}
