// Escenarios de la spec interfaz-web.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App.jsx'

function montar(ruta = '/') {
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <App />
    </MemoryRouter>,
  )
}

function backendDisponible() {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => ({ ok: true, json: async () => ({ estado: 'ok', version: '0.1.0' }) })),
  )
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('estado del backend', () => {
  it('indica conectado con la versión cuando el backend responde', async () => {
    backendDisponible()
    montar()
    expect(await screen.findByText('Backend: conectado (v0.1.0)')).toBeTruthy()
    expect(fetch).toHaveBeenCalledWith('/api/salud')
  })

  it('indica sin conexión y sigue mostrando la pantalla cuando el backend no responde', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))))
    montar()
    expect(await screen.findByText('Backend: sin conexión')).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Subir requisitos' })).toBeTruthy()
  })

  it('indica sin conexión cuando el backend responde con error', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 502 })))
    montar()
    expect(await screen.findByText('Backend: sin conexión')).toBeTruthy()
  })
})

describe('navegación', () => {
  it('muestra cada pantalla al pulsar su enlace', async () => {
    backendDisponible()
    montar()
    for (const nombre of ['Resultado', 'Informe', 'Subir requisitos']) {
      fireEvent.click(screen.getByRole('link', { name: nombre }))
      expect(screen.getByRole('heading', { name: nombre })).toBeTruthy()
    }
    await screen.findByText('Backend: conectado (v0.1.0)')
  })

  it.each([
    ['/', 'Subir requisitos'],
    ['/resultado', 'Resultado'],
    ['/informe', 'Informe'],
  ])('abre %s directamente', async (ruta, titulo) => {
    backendDisponible()
    montar(ruta)
    expect(screen.getByRole('heading', { name: titulo })).toBeTruthy()
    await screen.findByText('Backend: conectado (v0.1.0)')
  })
})
