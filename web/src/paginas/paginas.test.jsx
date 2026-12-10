// Escenarios que el cambio informe-web añade a la spec interfaz-web.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from '../App.jsx'
import { ajustes } from '../api.js'
import { bloqueDe } from '../Codigo.jsx'
import { corridaPorDefecto } from '../corridas.jsx'
import { HERRAMIENTA, REFERENCIA, backendSimulado, rutas } from '../datos-de-prueba/backendSimulado.js'

function montar(ruta, extra) {
  vi.stubGlobal('fetch', backendSimulado(extra))
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <App />
    </MemoryRouter>,
  )
}

const fila = (texto) => screen.getByText(texto).closest('tr')
const resaltadas = (etiqueta) =>
  [...screen.getByLabelText(etiqueta).querySelectorAll('.linea.resaltada')].map((l) => l.textContent.trimEnd())

beforeEach(() => {
  ajustes.intervaloMs = 1
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('pantalla Subir requisitos', () => {
  it('lista los dispositivos de entradas/ y las corridas guardadas de cada uno', async () => {
    montar('/')
    const enchufe = await screen.findByRole('region', { name: 'Dispositivo enchufe' })
    expect(within(enchufe).getByRole('heading', { name: /enchufe · 4 requisitos/ })).toBeTruthy()
    expect(within(fila(HERRAMIENTA)).getByRole('status').textContent).toBe('Terminado')
    expect(within(fila(REFERENCIA)).getByRole('status').textContent).toBe('Sin ejecutar')
    expect(within(fila(REFERENCIA)).queryByRole('link', { name: 'Ver informe' })).toBeNull()
    // Los prompts se pueden ver aunque la corrida no se haya ejecutado.
    expect(within(fila(REFERENCIA)).getByRole('link', { name: 'Ver prompts' }).getAttribute('href')).toBe(
      `/prompts?corrida=${encodeURIComponent(REFERENCIA)}`,
    )
  })

  it('lanza una corrida guardada, muestra el progreso y al terminar enlaza a su resultado y su informe', async () => {
    const estados = [
      { corrida: REFERENCIA, estado: 'en_curso', paso: 'ejecucion', mensaje: null },
      { corrida: REFERENCIA, estado: 'en_curso', paso: 'informe', mensaje: null },
      { corrida: REFERENCIA, estado: 'terminado', paso: null, mensaje: null },
    ]
    const vistos = []
    montar('/', {
      [`POST /api/corridas/${REFERENCIA}/ejecutar`]: {
        corrida: REFERENCIA,
        estado: 'en_curso',
        paso: 'transformacion',
        mensaje: null,
      },
      [`/api/corridas/${REFERENCIA}/estado`]: () => estados.shift(),
    })
    const corrida = within(await screen.findByText(REFERENCIA).then((c) => c.closest('tr')))
    const estado = corrida.getByRole('status')
    new MutationObserver(() => vistos.push(estado.textContent)).observe(estado, {
      childList: true,
      characterData: true,
      subtree: true,
    })

    fireEvent.click(corrida.getByRole('button', { name: 'Ejecutar' }))

    await waitFor(() => expect(estado.textContent).toBe('Terminado'))
    expect(vistos).toEqual([
      'En curso (1 de 3): transformación',
      'En curso (2 de 3): ejecución de las pruebas',
      'En curso (3 de 3): informe',
      'Terminado',
    ])
    expect(fetch).toHaveBeenCalledWith(`/api/corridas/${REFERENCIA}/ejecutar`, { method: 'POST' })
    expect(corrida.getByRole('link', { name: 'Ver resultado' }).getAttribute('href')).toBe(
      `/resultado?corrida=${REFERENCIA}`,
    )
    expect(corrida.getByRole('link', { name: 'Ver informe' }).getAttribute('href')).toBe(
      `/informe?corrida=${REFERENCIA}`,
    )
    expect(corrida.getByRole('button', { name: 'Ejecutar' }).disabled).toBe(false)
  })

  it('muestra el motivo cuando la ejecución falla', async () => {
    montar('/', {
      [`POST /api/corridas/${REFERENCIA}/ejecutar`]: { corrida: REFERENCIA, estado: 'en_curso', paso: 'transformacion' },
      [`/api/corridas/${REFERENCIA}/estado`]: {
        corrida: REFERENCIA,
        estado: 'error',
        paso: null,
        mensaje: 'la corrida no tiene pruebas/test_*.py',
      },
    })
    const corrida = within(await screen.findByText(REFERENCIA).then((c) => c.closest('tr')))
    fireEvent.click(corrida.getByRole('button', { name: 'Ejecutar' }))
    await waitFor(() =>
      expect(corrida.getByRole('status').textContent).toBe('Error: la corrida no tiene pruebas/test_*.py'),
    )
    expect(corrida.queryByRole('link', { name: 'Ver informe' })).toBeNull()
  })

  it('sigue el progreso de una corrida que ya estaba en curso', async () => {
    montar('/', {
      [`POST /api/corridas/${REFERENCIA}/ejecutar`]: { error: 409, detalle: 'ya se está ejecutando' },
      [`/api/corridas/${REFERENCIA}/estado`]: { corrida: REFERENCIA, estado: 'terminado', paso: null, mensaje: null },
    })
    const corrida = within(await screen.findByText(REFERENCIA).then((c) => c.closest('tr')))
    fireEvent.click(corrida.getByRole('button', { name: 'Ejecutar' }))
    await waitFor(() => expect(corrida.getByRole('status').textContent).toBe('Terminado'))
  })

  it('muestra el enchufe antes que los demás dispositivos', async () => {
    montar('/', {
      '/api/dispositivos': [
        { dispositivo: 'cerradura', requisitos: 11 },
        { dispositivo: 'enchufe', requisitos: 4 },
      ],
    })
    await screen.findByRole('region', { name: 'Dispositivo enchufe' })
    const nombres = screen
      .getAllByRole('region')
      .map((r) => r.getAttribute('aria-label'))
      .filter((nombre) => nombre.startsWith('Dispositivo'))
    expect(nombres).toEqual(['Dispositivo enchufe', 'Dispositivo cerradura'])
  })

  it('muestra primero las corridas de la herramienta y después las de la referencia', async () => {
    const corrida = (nombre, rama) => ({
      corrida: nombre,
      dispositivo: 'enchufe',
      rama,
      fecha: '2026-12-06T10:30:00+01:00',
      tiene_informe: false,
    })
    montar('/', {
      '/api/corridas': [
        corrida('20261206-1035-enchufe-referencia-1', 'referencia'),
        corrida('20261206-1030-enchufe-herramienta-1', 'herramienta'),
        corrida('20261206-1036-enchufe-referencia-2', 'referencia'),
        corrida('20261206-1031-enchufe-herramienta-2', 'herramienta'),
      ],
    })
    const enchufe = await screen.findByRole('region', { name: 'Dispositivo enchufe' })
    const nombres = within(enchufe)
      .getAllByRole('rowheader')
      .map((celda) => celda.textContent)
    expect(nombres).toEqual([
      '20261206-1030-enchufe-herramienta-1',
      '20261206-1031-enchufe-herramienta-2',
      '20261206-1035-enchufe-referencia-1',
      '20261206-1036-enchufe-referencia-2',
    ])
  })

  it('avisa cuando no hay dispositivos ni corridas', async () => {
    montar('/', { '/api/dispositivos': [], '/api/corridas': [] })
    expect(await screen.findByText(/No hay ningún dispositivo/)).toBeTruthy()
  })
})

// Escenarios que el cambio demo-en-vivo añade a la spec interfaz-web.
describe('demo en vivo', () => {
  const DEMO_H = 'demo-20261210-1130-enchufe-herramienta-1'
  const DEMO_R = 'demo-20261210-1135-enchufe-referencia-1'
  const GENERADA = 'demo-20261210-1200-enchufe-herramienta-1'
  const enDemo = (corrida, rama) => ({
    corrida,
    dispositivo: 'enchufe',
    rama,
    fecha: '2026-12-10T12:00:00+01:00',
    tiene_informe: false,
  })
  const previas = [enDemo(DEMO_R, 'referencia'), enDemo(DEMO_H, 'herramienta')]
  const demo = (corridas, disponible = true) => ({
    generacion_disponible: disponible,
    motivo: disponible ? null : 'Para generar en vivo, levanta el sistema con COPILOT_GITHUB_TOKEN en el entorno.',
    corridas,
  })
  const bloqueDemo = () => screen.findByRole('region', { name: 'Demo en vivo' })
  const generador = (bloque, nombre) => within(within(bloque).getByRole('button', { name: nombre }).parentElement)

  it('sin token desactiva Generar, lo explica y deja ejecutar las corridas de la demo', async () => {
    montar('/', {
      '/api/demo': demo(previas, false),
      [`POST /api/corridas/${DEMO_H}/ejecutar`]: { corrida: DEMO_H, estado: 'terminado', paso: null, mensaje: null },
    })
    const bloque = await bloqueDemo()
    await within(bloque).findByText(DEMO_H)
    expect(within(bloque).getByRole('button', { name: 'Generar con la herramienta' }).disabled).toBe(true)
    expect(within(bloque).getByRole('button', { name: 'Generar con la IA directa' }).disabled).toBe(true)
    expect(within(bloque).getByText(/COPILOT_GITHUB_TOKEN/)).toBeTruthy()
    // Primero la herramienta y después la referencia.
    expect(within(bloque).getAllByRole('rowheader').map((c) => c.textContent)).toEqual([DEMO_H, DEMO_R])
    const fila = within(within(bloque).getByText(DEMO_H).closest('tr'))
    expect(fila.getByRole('status').textContent).toBe('Sin ejecutar')
    fireEvent.click(fila.getByRole('button', { name: 'Ejecutar' }))
    await waitFor(() => expect(fila.getByRole('status').textContent).toBe('Terminado'))
    expect(fila.getByRole('link', { name: 'Ver informe' }).getAttribute('href')).toBe(
      `/informe?corrida=${encodeURIComponent(DEMO_H)}`,
    )
    // Las corridas de la demo no se mezclan con las del dispositivo.
    const enchufe = await screen.findByRole('region', { name: 'Dispositivo enchufe' })
    expect(within(enchufe).queryByText(DEMO_H)).toBeNull()
  })

  it('genera con la herramienta, enseña que está generando y al terminar añade la corrida sin ejecutar', async () => {
    let generada = false
    const estados = [
      { dispositivo: 'enchufe', rama: 'herramienta', estado: 'en_curso', inicio: '2026-12-10T12:00:00+01:00' },
      { dispositivo: 'enchufe', rama: 'herramienta', estado: 'terminado', corrida: GENERADA },
    ]
    const llamadas = []
    montar('/', {
      '/api/demo': () => demo(generada ? [...previas, enDemo(GENERADA, 'herramienta')] : previas),
      'POST /api/demo/generar': () => {
        llamadas.push('generar')
        return { dispositivo: 'enchufe', rama: 'herramienta', estado: 'en_curso', inicio: '2026-12-10T12:00:00+01:00' }
      },
      '/api/demo/generar/enchufe/herramienta': () => {
        if (!llamadas.length) return { dispositivo: 'enchufe', rama: 'herramienta', estado: 'sin_generar' }
        const estado = estados.shift() ?? { dispositivo: 'enchufe', rama: 'herramienta', estado: 'terminado', corrida: GENERADA }
        if (estado.estado === 'terminado') generada = true
        return estado
      },
    })
    const bloque = await bloqueDemo()
    const boton = await within(bloque).findByRole('button', { name: 'Generar con la herramienta' })
    expect(boton.disabled).toBe(false)
    fireEvent.click(boton)
    expect(generador(bloque, 'Generar con la herramienta').getByRole('status').textContent).toMatch(/^Generando…/)
    expect(boton.disabled).toBe(true)
    const fila = await within(bloque).findByText(GENERADA).then((c) => within(c.closest('tr')))
    expect(fila.getByRole('status').textContent).toBe('Sin ejecutar')
    expect(generador(bloque, 'Generar con la herramienta').getByRole('status').textContent).toBe(
      `Generada: ${GENERADA}`,
    )
    expect(llamadas).toEqual(['generar'])
  })

  it('muestra el error de una generación que falla', async () => {
    montar('/', {
      '/api/demo': demo(previas),
      'POST /api/demo/generar': { error: 503, detalle: 'Sin credenciales de Copilot.' },
    })
    const bloque = await bloqueDemo()
    fireEvent.click(await within(bloque).findByRole('button', { name: 'Generar con la IA directa' }))
    await waitFor(() =>
      expect(generador(bloque, 'Generar con la IA directa').getByRole('status').textContent).toBe(
        'Error: Sin credenciales de Copilot.',
      ),
    )
  })

  it('reinicia la demo tras confirmarlo', async () => {
    let reiniciada = false
    const confirmar = vi.spyOn(window, 'confirm').mockReturnValue(true)
    montar('/', {
      '/api/demo': () => demo(reiniciada ? [] : [...previas, enDemo(GENERADA, 'herramienta')]),
      'POST /api/demo/reiniciar': () => {
        reiniciada = true
        return { borradas: [DEMO_H, DEMO_R, GENERADA] }
      },
    })
    const bloque = await bloqueDemo()
    await within(bloque).findByText(GENERADA)
    fireEvent.click(within(bloque).getByRole('button', { name: 'Reiniciar demo' }))
    await waitFor(() => expect(within(bloque).queryByText(GENERADA)).toBeNull())
    expect(confirmar).toHaveBeenCalledOnce()
    expect(within(bloque).queryByText(DEMO_H)).toBeNull()
    expect(within(bloque).getByText(/Todavía no hay corridas en la demo/)).toBeTruthy()
    confirmar.mockRestore()
  })
})

describe('pantalla Resultado', () => {
  it('muestra el modelo, las pruebas y la validación de una corrida que necesitó correcciones', async () => {
    montar(`/resultado?corrida=${HERRAMIENTA}`)
    expect(await screen.findByText('Válida tras 2 intentos.')).toBeTruthy()
    const [primero, segundo] = screen.getAllByRole('listitem')
    expect(primero.textContent).toContain('Intento 1: 1 error')
    expect(within(primero).getByText('tema_no_declarado')).toBeTruthy()
    expect(within(primero).getByText(/no está declarado en temas/)).toBeTruthy()
    expect(segundo.textContent).toBe('Intento 2: válido, sin errores')
    expect(screen.getByLabelText('Modelo SysML v2').textContent).toContain('verification def VER_001 {')
    expect(screen.getByLabelText('Pruebas test_enchufe.py').textContent).toContain('def test_VER_001(enchufe):')
    expect(screen.getByRole('link', { name: 'Ver el informe de esta corrida' })).toBeTruthy()
  })

  it('explica que la referencia no pasa por la validación', async () => {
    montar(`/resultado?corrida=${REFERENCIA}`)
    expect(await screen.findByText(/no pasa por la validación/)).toBeTruthy()
    expect(screen.getByLabelText('Modelo SysML v2').textContent).toContain('verification def VerificarEncendido')
    expect(screen.getByText('Todavía no se ha ejecutado.', { exact: false })).toBeTruthy()
  })

  it('sin corrida en la URL abre la última de la herramienta con informe y deja elegir otra', async () => {
    montar('/resultado')
    expect(await screen.findByText('Válida tras 2 intentos.')).toBeTruthy()
    fireEvent.change(screen.getByLabelText('Corrida'), { target: { value: REFERENCIA } })
    expect(await screen.findByText(/no pasa por la validación/)).toBeTruthy()
  })

  it('avisa de una corrida que no existe', async () => {
    montar('/resultado?corrida=20261206-1030-enchufe-herramienta-9', {
      '/api/corridas/20261206-1030-enchufe-herramienta-9': { error: 404, detalle: 'No existe la corrida.' },
    })
    expect(await screen.findByText('No existe la corrida.')).toBeTruthy()
  })

  it('avisa cuando la corrida todavía no tiene modelo ni pruebas', async () => {
    const sinTransformar = { ...rutas[`/api/corridas/${HERRAMIENTA}`], modelo: null, pruebas: [] }
    montar(`/resultado?corrida=${HERRAMIENTA}`, { [`/api/corridas/${HERRAMIENTA}`]: sinTransformar })
    expect(await screen.findByText(/todavía no tiene modelo/)).toBeTruthy()
    expect(screen.getByText(/todavía no tiene pruebas/)).toBeTruthy()
  })
})

describe('pantalla Informe', () => {
  it('muestra cada requisito con su veredicto, su trazabilidad y la cobertura', async () => {
    montar(`/informe?corrida=${HERRAMIENTA}`)
    await screen.findByRole('table')
    const veredictos = ['REQ-001', 'REQ-002', 'REQ-003', 'REQ-004'].map((id) => {
      const celdas = within(screen.getByRole('rowheader', { name: new RegExp(`^${id}`) }).closest('tr')).getAllByRole('cell')
      return celdas.map((c) => c.textContent)
    })
    expect(veredictos).toEqual([
      ['Cumple', 'VER_001', 'test_VER_001'],
      ['Cumple', 'VER_002', 'test_VER_002'],
      ['Falla', 'VER_003', 'test_VER_003'],
      ['Sin prueba', 'REQ_004', 'Sin prueba'],
    ])
    expect(screen.getByRole('rowheader', { name: /^REQ-001/ }).textContent).toContain('El enchufe debe encenderse')

    const cobertura = within(screen.getByLabelText('Cobertura de la corrida'))
    const metrica = (nombre) => cobertura.getByText(nombre).nextSibling.textContent
    expect(metrica('Requisitos')).toBe('4')
    expect(metrica('Con prueba')).toBe('3 (75 %)')
    expect(metrica('Cumplen')).toBe('2 (50 %)')
    expect(metrica('Fallan')).toBe('1 (25 %)')
    expect(metrica('Sin prueba')).toBe('1 (25 %)')
  })

  it('el enlace de la prueba de REQ-001 muestra la función test_VER_001 dentro de las pruebas', async () => {
    montar(`/informe?corrida=${HERRAMIENTA}`)
    fireEvent.click(await screen.findByRole('link', { name: 'test_VER_001' }))
    expect(await screen.findByRole('heading', { name: 'Resultado' })).toBeTruthy()
    await screen.findByLabelText('Pruebas test_enchufe.py')
    expect(resaltadas('Pruebas test_enchufe.py')).toEqual([
      '@pytest.mark.verifica("REQ-001")',
      'def test_VER_001(enchufe):',
      '    enchufe.publicar("cmnd/enchufe/POWER", "OFF")',
      '    respuesta = enchufe.publicar("cmnd/enchufe/POWER", "ON")',
      '    assert respuesta.get("stat/enchufe/POWER") == "ON"',
    ])
    expect(resaltadas('Modelo SysML v2')).toEqual([])
  })

  it('el enlace del elemento del modelo muestra su verification def', async () => {
    montar(`/informe?corrida=${HERRAMIENTA}`)
    fireEvent.click(await screen.findByRole('link', { name: 'VER_003' }))
    await screen.findByLabelText('Modelo SysML v2')
    expect(resaltadas('Modelo SysML v2')).toEqual([
      '    verification def VER_003 {',
      '        subject enchufe : Enchufe;',
      '        objective { verify requirement REQ_003; }',
      '    }',
    ])
  })

  it('explica que una corrida sin ejecutar no tiene informe', async () => {
    montar(`/informe?corrida=${REFERENCIA}`, {
      [`/api/corridas/${REFERENCIA}/informe`]: { error: 404, detalle: 'todavía no se ha ejecutado' },
    })
    expect(await screen.findByText(/todavía no se ha ejecutado, así que no tiene informe/)).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Ejecútala desde «Subir requisitos»' }).getAttribute('href')).toBe('/')
    expect(screen.queryByRole('table')).toBeNull()
  })

  it('enseña las pruebas que no dicen qué requisito verifican', async () => {
    const informe = {
      ...rutas[`/api/corridas/${HERRAMIENTA}/informe`],
      pruebas_sin_requisito: ['test_la_telemetria_incluye_power'],
    }
    montar(`/informe?corrida=${HERRAMIENTA}`, { [`/api/corridas/${HERRAMIENTA}/informe`]: informe })
    expect(await screen.findByText('test_la_telemetria_incluye_power')).toBeTruthy()
  })

  it('la navegación conserva la corrida elegida', async () => {
    montar(`/informe?corrida=${HERRAMIENTA}`)
    await screen.findByRole('table')
    expect(screen.getByRole('link', { name: 'Resultado' }).getAttribute('href')).toBe(`/resultado?corrida=${HERRAMIENTA}`)
    expect(screen.getByRole('link', { name: 'Prompts' }).getAttribute('href')).toBe(`/prompts?corrida=${HERRAMIENTA}`)
    expect(screen.getByRole('link', { name: 'Subir requisitos' }).getAttribute('href')).toBe('/')
  })
})

// Escenarios que el cambio errores-en-la-web añade a la spec interfaz-web.
describe('errores inyectados', () => {
  const error = (id, estado, pruebas = []) => ({
    id,
    requisito: `REQ-0${id.slice(1)} (algo)`,
    comportamiento: `Comportamiento de \`${id}\``,
    estado,
    pruebas,
  })

  it('el informe dice qué errores detecta la corrida y con qué pruebas', async () => {
    montar(`/informe?corrida=${HERRAMIENTA}`, {
      [`/api/corridas/${HERRAMIENTA}/errores`]: {
        errores: [error('E01', 'detectado', ['test_VER_001']), error('E02', 'no_detectado'), error('E03', 'sin_ejecutar')],
        ejecutados: 2,
        detectados: 1,
      },
    })
    const seccion = await screen.findByRole('region', { name: 'Errores inyectados' })
    expect(seccion.querySelector('.total-detectados').textContent).toBe('Detecta 1 de 2 errores ejecutados · 1 sin ejecutar con esta corrida')
    const filas = within(seccion).getAllByRole('row').slice(1)
    expect(filas.map((f) => within(f).getByRole('rowheader').querySelector('.id-requisito').textContent)).toEqual(['E01', 'E02'])
    expect(within(filas[0]).getByText('Detectado')).toBeTruthy()
    expect(within(filas[0]).getByRole('link', { name: 'test_VER_001' }).getAttribute('href')).toBe(
      `/resultado?corrida=${encodeURIComponent(HERRAMIENTA)}&prueba=test_VER_001`,
    )
    expect(within(filas[1]).getByText('No detectado')).toBeTruthy()
    expect(within(filas[1]).getByText('Ninguna prueba lo nota')).toBeTruthy()
    // Las comillas invertidas de errores.md se ven como código.
    expect(within(filas[0]).getByText('E01', { selector: 'code' })).toBeTruthy()
  })

  it('avisa si la corrida no se ha ejecutado contra ningún enchufe con errores', async () => {
    montar(`/informe?corrida=${HERRAMIENTA}`, {
      [`/api/corridas/${HERRAMIENTA}/errores`]: { errores: [error('E01', 'sin_ejecutar')], ejecutados: 0, detectados: 0 },
    })
    expect(await screen.findByText(/no se ha ejecutado contra ningún enchufe con errores/)).toBeTruthy()
  })

  it('en la demo, ejecuta con el enchufe con error después del correcto y dice si lo detecta', async () => {
    const H = 'demo-20261210-1130-enchufe-herramienta-1'
    const R = 'demo-20261210-1135-enchufe-referencia-1'
    let ejecutada = false
    const corrida = (nombre, rama, tiene_informe, con_error) => ({
      corrida: nombre,
      dispositivo: 'enchufe',
      rama,
      fecha: '2026-12-10T12:00:00+01:00',
      tiene_informe,
      con_error,
    })
    const estados = [
      { corrida: H, variante: 'E03', estado: 'en_curso', paso: 'espera', mensaje: null },
      { corrida: H, variante: 'E03', estado: 'terminado', paso: null, mensaje: null },
    ]
    montar('/', {
      '/api/demo': () => ({
        generacion_disponible: true,
        motivo: null,
        enchufe_con_error: { id: 'E03', requisito: 'REQ-006 (`TOGGLE` conmuta)', comportamiento: '`TOGGLE` siempre enciende.' },
        corridas: [
          corrida(H, 'herramienta', true, ejecutada ? 'detectado' : 'sin_ejecutar'),
          corrida(R, 'referencia', false, 'sin_ejecutar'),
        ],
      }),
      [`POST /api/corridas/${H}/ejecutar?variante=E03`]: () => {
        ejecutada = true
        return { corrida: H, variante: 'E03', estado: 'en_curso', paso: 'ejecucion', mensaje: null }
      },
      [`/api/corridas/${H}/estado?variante=E03`]: () => estados.shift() ?? estados.at(-1),
    })
    const bloque = await screen.findByRole('region', { name: 'Demo en vivo' })
    await within(bloque).findByText(H)
    expect((await within(bloque).findByText(/Enchufe con error: E03/)).closest('p').textContent).toMatch(/Rompe REQ-006/)
    const filaH = within(within(bloque).getByText(H).closest('tr'))
    const filaR = within(within(bloque).getByText(R).closest('tr'))
    // La referencia aún no se ha probado con el enchufe correcto.
    expect(filaR.getByRole('button', { name: 'Ejecutar con E03' }).disabled).toBe(true)
    fireEvent.click(filaH.getByRole('button', { name: 'Ejecutar con E03' }))
    await waitFor(() => expect(filaH.getByRole('status').textContent).toBe('TerminadoCon E03: lo detecta'))
  })
})

// Escenarios que el cambio prompts-en-la-web añade a la spec interfaz-web.
describe('pantalla Prompts', () => {
  it('va entre Resultado e Informe en la navegación', async () => {
    montar('/')
    await screen.findByRole('region', { name: 'Dispositivo enchufe' })
    const enlaces = within(screen.getByRole('navigation')).getAllByRole('link').map((e) => e.textContent)
    expect(enlaces).toEqual(['Subir requisitos', 'Resultado', 'Prompts', 'Informe'])
  })

  it('muestra los mensajes enviados a la IA en orden, con sus respuestas plegadas', async () => {
    montar(`/prompts?corrida=${HERRAMIENTA}`)
    expect(await screen.findByRole('heading', { level: 1, name: 'Prompts' })).toBeTruthy()
    const mensajes = await screen.findAllByRole('listitem', { name: /^Mensaje/ })
    expect(mensajes.map((m) => m.getAttribute('aria-label'))).toEqual([
      'Mensaje 1: Prompt de sistema',
      'Mensaje 2: Requisitos y contexto',
      'Mensaje 3: Corrección con los errores de validación',
    ])
    const correccion = within(mensajes[2])
    expect(correccion.getByText(/stat\/enchufe\/ESTADO/)).toBeTruthy()
    const respuestas = mensajes[2].querySelectorAll('details')
    expect([...respuestas].map((d) => d.querySelector('summary code').textContent)).toEqual([
      'respuestas/03-respuesta.md',
      'respuestas/03-submit_model.json',
    ])
    expect([...respuestas].every((d) => !d.open)).toBe(true)
    expect(mensajes[0].querySelectorAll('details')).toHaveLength(0)
  })

  it('avisa si la corrida no guarda prompts', async () => {
    montar(`/prompts?corrida=${REFERENCIA}`, { [`/api/corridas/${REFERENCIA}/prompts`]: [] })
    expect(await screen.findByText(/no guarda los prompts/)).toBeTruthy()
  })
})

describe('utilidades', () => {
  it('corridaPorDefecto prefiere la última de la herramienta con informe', () => {
    const corrida = (nombre, rama, tiene_informe) => ({ corrida: nombre, rama, tiene_informe })
    expect(corridaPorDefecto([])).toBeNull()
    expect(corridaPorDefecto([corrida('a', 'herramienta', false), corrida('b', 'referencia', false)])).toBe('a')
    expect(corridaPorDefecto([corrida('a', 'herramienta', false), corrida('b', 'referencia', true)])).toBe('b')
    expect(
      corridaPorDefecto([corrida('a', 'herramienta', true), corrida('b', 'herramienta', true), corrida('c', 'referencia', true)]),
    ).toBe('b')
  })

  it('bloqueDe no encuentra nada si la definición no está', () => {
    expect(bloqueDe(['def test_a():', '    pass'], 'test_b')).toBeNull()
    expect(bloqueDe(['requirement def REQ_004 {', '    doc /* … */', '}', 'part def P;'], 'REQ_004')).toEqual([0, 2])
    expect(bloqueDe(['part def Rele;', 'part def Otro;'], 'Rele')).toEqual([0, 0])
  })
})
