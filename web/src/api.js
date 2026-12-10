// Cliente de la API del backend. Todas las rutas pasan por el proxy /api de la propia web.
import { useEffect, useState } from 'react'

// Cada cuánto se pregunta por el progreso de una corrida en curso. Las pruebas lo bajan.
export const ajustes = { intervaloMs: 1000 }

export class ErrorDeApi extends Error {
  constructor(mensaje, estado) {
    super(mensaje)
    this.estado = estado
  }
}

async function pedir(ruta, opciones) {
  let respuesta
  try {
    respuesta = await (opciones ? fetch(ruta, opciones) : fetch(ruta))
  } catch {
    throw new ErrorDeApi('No se ha podido contactar con el backend.', 0)
  }
  if (!respuesta.ok) {
    let detalle = `El backend ha respondido con el error ${respuesta.status}.`
    try {
      const cuerpo = await respuesta.json()
      if (typeof cuerpo?.detail === 'string') detalle = cuerpo.detail
    } catch {
      // La respuesta de error no traía un cuerpo JSON: vale el mensaje genérico.
    }
    throw new ErrorDeApi(detalle, respuesta.status)
  }
  return respuesta.json()
}

const lista = (dato) => (Array.isArray(dato) ? dato : [])
const deCorrida = (corrida, resto = '') => `/api/corridas/${encodeURIComponent(corrida)}${resto}`
const conVariante = (variante) => (variante ? `?variante=${encodeURIComponent(variante)}` : '')

export const api = {
  dispositivos: async () => lista(await pedir('/api/dispositivos')),
  corridas: async () => lista(await pedir('/api/corridas')),
  corrida: (nombre) => pedir(deCorrida(nombre)),
  informe: (nombre) => pedir(deCorrida(nombre, '/informe')),
  prompts: async (nombre) => lista(await pedir(deCorrida(nombre, '/prompts'))),
  // Sin variante, contra el enchufe correcto; con ella (E03…), contra el enchufe con error de la demo.
  estado: (nombre, variante) => pedir(deCorrida(nombre, '/estado') + conVariante(variante)),
  ejecutar: (nombre, variante) => pedir(deCorrida(nombre, '/ejecutar') + conVariante(variante), { method: 'POST' }),
  errores: (nombre) => pedir(deCorrida(nombre, '/errores')),
  // Demo en vivo (cambio demo-en-vivo): corridas de demo/, generar con el LLM y reiniciar.
  demo: () => pedir('/api/demo'),
  generar: (dispositivo, rama) =>
    pedir('/api/demo/generar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dispositivo, rama }),
    }),
  estadoGeneracion: (dispositivo, rama) =>
    pedir(`/api/demo/generar/${encodeURIComponent(dispositivo)}/${encodeURIComponent(rama)}`),
  reiniciarDemo: () => pedir('/api/demo/reiniciar', { method: 'POST' }),
}

// Carga datos al montar el componente y cada vez que cambia `clave`.
export function useCarga(cargar, clave) {
  const [estado, setEstado] = useState({ clave, cargando: true, datos: null, error: null })

  useEffect(() => {
    let activo = true
    cargar().then(
      (datos) => activo && setEstado({ clave, cargando: false, datos, error: null }),
      (error) => activo && setEstado({ clave, cargando: false, datos: null, error }),
    )
    return () => {
      activo = false
    }
    // `cargar` se crea en cada render; lo que decide cuándo recargar es `clave`.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave])

  // Mientras llegan los datos de una clave nueva no se enseñan los de la anterior.
  return estado.clave === clave ? estado : { clave, cargando: true, datos: null, error: null }
}
