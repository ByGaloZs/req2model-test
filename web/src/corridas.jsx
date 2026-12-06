// Elección de la corrida que muestran las pantallas «Resultado» e «Informe».
import { useSearchParams } from 'react-router-dom'
import { api, useCarga } from './api.js'

// Sin corrida en la URL: la última de la herramienta que ya tenga informe; si no hay, la última.
export function corridaPorDefecto(corridas) {
  const conInforme = corridas.filter((c) => c.tiene_informe)
  const candidatas = conInforme.length ? conInforme : corridas
  const elegida = candidatas.findLast((c) => c.rama === 'herramienta') ?? candidatas.at(-1)
  return elegida?.corrida ?? null
}

export function useCorridaElegida() {
  const [parametros, setParametros] = useSearchParams()
  const { cargando, datos, error } = useCarga(api.corridas, 'corridas')
  const corridas = datos ?? []
  return {
    cargando,
    error,
    corridas,
    elegida: parametros.get('corrida') ?? corridaPorDefecto(corridas),
    elegir: (nombre) => setParametros({ corrida: nombre }),
  }
}

export function SelectorDeCorrida({ corridas, elegida, elegir }) {
  const nombres = corridas.map((c) => c.corrida)
  return (
    <label className="selector">
      Corrida{' '}
      <select value={elegida ?? ''} onChange={(e) => elegir(e.target.value)}>
        {elegida && !nombres.includes(elegida) && <option value={elegida}>{elegida}</option>}
        {corridas.map((c) => (
          <option key={c.corrida} value={c.corrida}>
            {c.corrida} ({c.rama})
          </option>
        ))}
      </select>
    </label>
  )
}

// Aviso común mientras cargan las corridas, si fallan o si no hay ninguna; null si no hay nada que avisar.
export function avisoDeCorridas({ cargando, error, corridas }) {
  if (cargando) return <p>Cargando las corridas…</p>
  if (error) return <p className="aviso error">{error.message}</p>
  if (!corridas.length)
    return <p className="aviso">Todavía no hay ninguna corrida guardada en <code>salidas/</code>.</p>
  return null
}
