import { NavLink, Route, Routes, useLocation } from 'react-router-dom'
import EstadoBackend from './EstadoBackend.jsx'
import SubirRequisitos from './paginas/SubirRequisitos.jsx'
import Resultado from './paginas/Resultado.jsx'
import Prompts from './paginas/Prompts.jsx'
import Informe from './paginas/Informe.jsx'

export default function App() {
  // La corrida elegida viaja en la URL (?corrida=…) y se conserva al cambiar de pantalla.
  const corrida = new URLSearchParams(useLocation().search).get('corrida')
  const con = (ruta) => (corrida ? `${ruta}?corrida=${encodeURIComponent(corrida)}` : ruta)
  return (
    <>
      <header>
        <strong>req2model-test</strong>
        <nav>
          <NavLink to="/" end>Subir requisitos</NavLink>
          <NavLink to={con('/resultado')}>Resultado</NavLink>
          <NavLink to={con('/prompts')}>Prompts</NavLink>
          <NavLink to={con('/informe')}>Informe</NavLink>
        </nav>
        <EstadoBackend />
      </header>
      <main>
        <Routes>
          <Route path="/" element={<SubirRequisitos />} />
          <Route path="/resultado" element={<Resultado />} />
          <Route path="/prompts" element={<Prompts />} />
          <Route path="/informe" element={<Informe />} />
        </Routes>
      </main>
    </>
  )
}
