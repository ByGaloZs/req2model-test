import { NavLink, Route, Routes } from 'react-router-dom'
import EstadoBackend from './EstadoBackend.jsx'
import SubirRequisitos from './paginas/SubirRequisitos.jsx'
import Resultado from './paginas/Resultado.jsx'
import Informe from './paginas/Informe.jsx'

export default function App() {
  return (
    <>
      <header>
        <strong>req2model-test</strong>
        <nav>
          <NavLink to="/" end>Subir requisitos</NavLink>
          <NavLink to="/resultado">Resultado</NavLink>
          <NavLink to="/informe">Informe</NavLink>
        </nav>
        <EstadoBackend />
      </header>
      <main>
        <Routes>
          <Route path="/" element={<SubirRequisitos />} />
          <Route path="/resultado" element={<Resultado />} />
          <Route path="/informe" element={<Informe />} />
        </Routes>
      </main>
    </>
  )
}
