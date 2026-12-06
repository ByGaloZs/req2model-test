import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ajustes, api, useCarga } from '../api.js'

const PASOS = {
  transformacion: 'transformación',
  ejecucion: 'ejecución de las pruebas',
  informe: 'informe',
}

const esperar = (ms) => new Promise((resolver) => setTimeout(resolver, ms))

function textoDelEstado({ estado, paso, mensaje }) {
  if (estado === 'en_curso') {
    const numero = Object.keys(PASOS).indexOf(paso) + 1
    return numero ? `En curso (${numero} de 3): ${PASOS[paso]}` : 'En curso'
  }
  if (estado === 'terminado') return 'Terminado'
  if (estado === 'error') return `Error: ${mensaje ?? 'la ejecución ha fallado'}`
  return 'Sin ejecutar'
}

function Corrida({ corrida, estado, alEjecutar }) {
  const enlace = `?corrida=${encodeURIComponent(corrida.corrida)}`
  return (
    <tr>
      <th scope="row">
        <code>{corrida.corrida}</code>
      </th>
      <td>{corrida.rama}</td>
      <td>{corrida.fecha.slice(0, 16).replace('T', ' ')}</td>
      <td role="status" className={`progreso ${estado.estado}`}>
        {textoDelEstado(estado)}
      </td>
      <td className="acciones">
        <button type="button" onClick={alEjecutar} disabled={estado.estado === 'en_curso'}>
          Ejecutar
        </button>
        <Link to={`/resultado${enlace}`}>Ver resultado</Link>
        {estado.estado === 'terminado' && <Link to={`/informe${enlace}`}>Ver informe</Link>}
      </td>
    </tr>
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

  return (
    <section>
      <h1>Subir requisitos</h1>
      <p>
        Los requisitos y el contexto de cada dispositivo están en la carpeta <code>entradas/</code> del
        repositorio. Generar una corrida nueva necesita credenciales de Copilot y se hace con la orden{' '}
        <code>python -m req2model.generacion</code>. Aquí se ejecutan las corridas ya guardadas, sin
        credenciales: se transforman, se ejecutan sus pruebas contra el dispositivo simulado y se genera
        su informe.
      </p>
      {cargando && <p>Cargando los dispositivos…</p>}
      {error && <p className="aviso error">{error.message}</p>}
      {datos && !dispositivos.length && (
        <p className="aviso">
          No hay ningún dispositivo en <code>entradas/</code> ni corridas en <code>salidas/</code>.
        </p>
      )}
      {dispositivos.map((d) => {
        const suyas = corridas.filter((c) => c.dispositivo === d.dispositivo)
        return (
          <section key={d.dispositivo} aria-label={`Dispositivo ${d.dispositivo}`}>
            <h2>
              {d.dispositivo}
              {d.requisitos !== null && <small> · {d.requisitos} requisitos</small>}
            </h2>
            {suyas.length ? (
              <table>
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
                  {suyas.map((c) => (
                    <Corrida
                      key={c.corrida}
                      corrida={c}
                      estado={lanzadas[c.corrida] ?? { estado: c.tiene_informe ? 'terminado' : 'sin_ejecutar' }}
                      alEjecutar={() => ejecutar(c.corrida)}
                    />
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="aviso">Este dispositivo todavía no tiene corridas guardadas.</p>
            )}
          </section>
        )
      })}
    </section>
  )
}
