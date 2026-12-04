import { useEffect, useState } from 'react'

// Consulta la salud del backend a través de la propia web (proxy /api).
export default function EstadoBackend() {
  const [estado, setEstado] = useState({ comprobado: false })

  useEffect(() => {
    let activo = true
    fetch('/api/salud')
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((salud) => activo && setEstado({ comprobado: true, version: salud.version }))
      .catch(() => activo && setEstado({ comprobado: true, version: null }))
    return () => {
      activo = false
    }
  }, [])

  if (!estado.comprobado) return <span className="estado">Backend: comprobando…</span>
  if (estado.version)
    return <span className="estado ok">Backend: conectado (v{estado.version})</span>
  return <span className="estado error">Backend: sin conexión</span>
}
