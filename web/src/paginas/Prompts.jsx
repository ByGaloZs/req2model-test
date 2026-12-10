// Pantalla «Prompts» (cambio prompts-en-la-web): lo que se envió a la IA y lo que respondió.
import { api, useCarga } from '../api.js'
import { avisoDeCorridas, SelectorDeCorrida, useCorridaElegida } from '../corridas.jsx'

const TIPOS = {
  sistema: 'Prompt de sistema',
  usuario: 'Requisitos y contexto',
  correccion: 'Corrección con los errores de validación',
}

async function cargar(corrida) {
  const [detalle, mensajes] = await Promise.all([api.corrida(corrida), api.prompts(corrida)])
  return { detalle, mensajes }
}

function Mensaje({ mensaje }) {
  const titulo = TIPOS[mensaje.tipo] ?? mensaje.tipo
  return (
    <li className={`bloque mensaje ${mensaje.tipo}`} aria-label={`Mensaje ${mensaje.numero}: ${titulo}`}>
      <h2>
        <span className="paso" aria-hidden="true">
          {mensaje.numero}
        </span>
        {titulo}
        <code>prompts/{mensaje.archivo}</code>
      </h2>
      <pre className="texto-prompt">{mensaje.contenido}</pre>
      {mensaje.respuestas.map((respuesta) => (
        <details key={respuesta.archivo} className="respuesta">
          <summary>
            Respuesta de la IA <code>respuestas/{respuesta.archivo}</code>
          </summary>
          <pre className="texto-prompt">{respuesta.contenido}</pre>
        </details>
      ))}
    </li>
  )
}

function PromptsDeCorrida({ corrida }) {
  const { cargando, datos, error } = useCarga(() => cargar(corrida), corrida)
  if (cargando) return <p>Cargando los prompts…</p>
  if (error) return <p className="aviso error">{error.message}</p>
  const { detalle, mensajes } = datos
  const modelo = detalle.meta.llm?.modelo
  return (
    <>
      <p className="ficha">
        Dispositivo <strong>{detalle.meta.dispositivo}</strong>, rama <strong>{detalle.meta.rama}</strong>
        {modelo && (
          <>
            , modelo <strong>{modelo}</strong>
          </>
        )}
        . Los mensajes que recibió la IA, en el orden en que se enviaron.
      </p>
      {mensajes.length ? (
        <ol className="conversacion">
          {mensajes.map((m) => (
            <Mensaje key={m.archivo} mensaje={m} />
          ))}
        </ol>
      ) : (
        <p className="aviso">Esta corrida no guarda los prompts que se enviaron a la IA.</p>
      )}
    </>
  )
}

export default function Prompts() {
  const corridas = useCorridaElegida()
  return (
    <section>
      <h1>Prompts</h1>
      {avisoDeCorridas(corridas) ?? <SelectorDeCorrida {...corridas} />}
      {corridas.elegida && <PromptsDeCorrida corrida={corridas.elegida} />}
    </section>
  )
}
