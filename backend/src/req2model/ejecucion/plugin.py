"""Plugin de pytest que apunta el resultado de cada prueba y el requisito que verifica.

Lo carga ``ejecutar`` con ``-p req2model.ejecucion.plugin --resultados <archivo>``.
Con ``--restablecer-simulador``, además devuelve el simulador de ``--dispositivo`` (por
defecto, el enchufe) a su estado de arranque antes de cada prueba (``restablecer.py``); si
no lo consigue, la prueba cuenta como error.
Lee los marcadores ``@pytest.mark.verifica("REQ-NNN")`` de cada prueba y, al terminar,
escribe la lista ``[{prueba, verifica, resultado}]`` de la spec ``salidas-guardadas``, con
una entrada por requisito cuando una prueba verifica varios.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

PASA, FALLA, ERROR = "pasa", "falla", "error"
REQUISITO = re.compile(r"REQ-\d+")
# Si una prueba tiene varios resultados (preparación, llamada, limpieza), gana el más grave.
_GRAVEDAD = {None: 0, PASA: 1, ERROR: 2, FALLA: 3}


def pytest_addoption(parser):
    parser.addoption("--resultados", default=None, help="archivo JSON donde se escriben los resultados")
    parser.addoption(
        "--restablecer-simulador",
        action="store_true",
        help="restablece el simulador (sim/<dispositivo>/control) antes de cada prueba",
    )
    parser.addoption(
        "--dispositivo", default="enchufe", help="dispositivo del simulador que se restablece (por defecto, enchufe)"
    )


def pytest_configure(config):
    config.addinivalue_line("markers", "verifica(requisito): requisito (REQ-NNN) que verifica la prueba")
    ruta = config.getoption("--resultados")
    if ruta:
        config.pluginmanager.register(Registro(Path(ruta)), "req2model-registro")
    if config.getoption("--restablecer-simulador"):
        config.pluginmanager.register(Preparacion(config.getoption("--dispositivo")), "req2model-restablecer")


def requisitos_de(item) -> list[str | None]:
    """Los requisitos de los marcadores ``verifica`` de la prueba, en orden y sin repetir.

    Se ignoran los marcadores que no tienen un único argumento con la forma REQ-NNN.
    Si no queda ninguno, devuelve ``[None]``: la prueba se guarda con ``"verifica": null``.
    """
    requisitos: list[str] = []
    # iter_markers da primero el decorador más cercano a la función; se invierte para seguir el orden del código.
    for marcador in reversed(list(item.iter_markers("verifica"))):
        if len(marcador.args) != 1:
            continue
        valor = marcador.args[0]
        if isinstance(valor, str) and REQUISITO.fullmatch(valor) and valor not in requisitos:
            requisitos.append(valor)
    return requisitos or [None]


def resultado_de(informe) -> str:
    """Traduce el informe de una fase de pytest a ``pasa``, ``falla`` o ``error``."""
    if informe.passed:
        return PASA
    if informe.failed and informe.when == "call":
        return FALLA
    # Fallo al preparar o limpiar la prueba, o prueba saltada: no se ha podido verificar.
    return ERROR


class Registro:
    def __init__(self, ruta: Path):
        self.ruta = ruta
        self.pruebas: dict[str, dict] = {}
        self.sin_cargar: list[str] = []

    def pytest_collectreport(self, report):
        # Un archivo que no se puede importar (error de sintaxis, import que falta…).
        if report.failed:
            self.sin_cargar.append(Path(report.nodeid).name or "pruebas")

    def pytest_itemcollected(self, item):
        self.pruebas[item.nodeid] = {"prueba": item.name, "verifica": requisitos_de(item), "resultado": None}

    def pytest_runtest_logreport(self, report):
        entrada = self.pruebas.get(report.nodeid)
        if entrada is None:
            return
        nuevo = resultado_de(report)
        if _GRAVEDAD[nuevo] > _GRAVEDAD[entrada["resultado"]]:
            entrada["resultado"] = nuevo

    def pytest_sessionfinish(self, session):
        resultados = [{"prueba": nombre, "verifica": None, "resultado": ERROR} for nombre in self.sin_cargar]
        # Una prueba recogida que no llegó a ejecutarse cuenta como error.
        # Una entrada por requisito: una prueba con varios marcadores ``verifica`` cuenta para todos.
        resultados += [
            {"prueba": e["prueba"], "verifica": requisito, "resultado": e["resultado"] or ERROR}
            for e in self.pruebas.values()
            for requisito in e["verifica"]
        ]
        self.ruta.write_text(json.dumps(resultados, ensure_ascii=False), encoding="utf-8")


class Preparacion:
    """Restablece el simulador antes de cada prueba con un único cliente MQTT por sesión."""

    def __init__(self, dispositivo: str = "enchufe") -> None:
        self.dispositivo = dispositivo
        self.restablecedor = None

    def pytest_runtest_setup(self, item):
        # Un fallo aquí es un fallo al preparar la prueba: el Registro lo apunta como error.
        from .restablecer import Restablecedor

        if self.restablecedor is None:
            self.restablecedor = Restablecedor(self.dispositivo)
        self.restablecedor.restablecer()

    def pytest_sessionfinish(self, session):
        if self.restablecedor is not None:
            self.restablecedor.cerrar()
