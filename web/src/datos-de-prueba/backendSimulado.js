// Simula `fetch` con respuestas reales de la API sobre las corridas de ejemplo.
// `respuestas-api.json` lo genera y lo vigila backend/tests/test_respuestas_para_la_web.py.
import { vi } from 'vitest'
import respuestas from './respuestas-api.json'

export const HERRAMIENTA = respuestas.herramienta
export const REFERENCIA = respuestas.referencia
export const rutas = respuestas.rutas

const error = (estado, detalle) => ({ ok: false, status: estado, json: async () => ({ detail: detalle }) })

// `extra` añade o cambia rutas. Clave: la ruta para GET o "POST <ruta>". Valor: el cuerpo JSON,
// una función que lo devuelve (para respuestas que cambian) o { error: 404, detalle: '…' }.
export function backendSimulado(extra = {}) {
  const tabla = { '/api/salud': { estado: 'ok', version: '0.1.0' }, ...rutas, ...extra }
  return vi.fn(async (ruta, opciones) => {
    const clave = opciones?.method === 'POST' ? `POST ${ruta}` : ruta
    if (!(clave in tabla)) return error(404, `No hay respuesta simulada para ${clave}`)
    const valor = typeof tabla[clave] === 'function' ? tabla[clave]() : tabla[clave]
    if (valor?.error) return error(valor.error, valor.detalle)
    return { ok: true, status: 200, json: async () => structuredClone(valor) }
  })
}
