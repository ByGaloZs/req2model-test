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

  it('avisa cuando no hay dispositivos ni corridas', async () => {
    montar('/', { '/api/dispositivos': [], '/api/corridas': [] })
    expect(await screen.findByText(/No hay ningún dispositivo/)).toBeTruthy()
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
    expect(screen.getByRole('link', { name: 'Subir requisitos' }).getAttribute('href')).toBe('/')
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
