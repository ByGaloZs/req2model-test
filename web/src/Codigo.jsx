// Muestra código línea a línea y resalta el bloque de una definición (un `def` de Python o de SysML v2).
import { useEffect, useRef } from 'react'

const sangria = (linea) => linea.length - linea.trimStart().length

// Líneas [inicio, fin] del bloque que empieza en `def <nombre>`, o null si no está.
export function bloqueDe(lineas, nombre) {
  const patron = new RegExp(`\\bdef\\s+${nombre.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`)
  const definicion = lineas.findIndex((linea) => patron.test(linea))
  if (definicion < 0) return null

  // Los decoradores de Python van justo encima y forman parte de la prueba.
  let inicio = definicion
  while (inicio > 0 && lineas[inicio - 1].trimStart().startsWith('@')) inicio -= 1

  const base = sangria(lineas[definicion])
  let fin = definicion
  for (let n = definicion + 1; n < lineas.length; n += 1) {
    const linea = lineas[n]
    if (!linea.trim()) continue
    if (sangria(linea) > base) fin = n
    else {
      // La llave que cierra una definición de SysML v2 está a la altura de su `def`.
      if (sangria(linea) === base && linea.trimStart().startsWith('}')) fin = n
      break
    }
  }
  return [inicio, fin]
}

export default function Codigo({ texto, etiqueta, resaltar }) {
  const lineas = texto.replace(/\n$/, '').split('\n')
  const bloque = resaltar ? bloqueDe(lineas, resaltar) : null
  const primera = useRef(null)

  useEffect(() => {
    // jsdom (las pruebas) no implementa scrollIntoView.
    primera.current?.scrollIntoView?.({ block: 'center' })
  }, [texto, resaltar])

  return (
    <pre className="codigo" aria-label={etiqueta}>
      <code>
        {lineas.map((linea, n) => {
          const dentro = bloque && n >= bloque[0] && n <= bloque[1]
          return (
            <span
              key={n}
              className={dentro ? 'linea resaltada' : 'linea'}
              ref={bloque && n === bloque[0] ? primera : undefined}
            >
              {linea}
              {'\n'}
            </span>
          )
        })}
      </code>
    </pre>
  )
}
