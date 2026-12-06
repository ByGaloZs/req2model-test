"""Plugin de pytest que apunta el resultado de cada prueba y el requisito que verifica.

Lo carga ``ejecutar`` con ``-p req2model.ejecucion.plugin --resultados <archivo>``.
Lee el marcador ``@pytest.mark.verifica("REQ-NNN")`` de cada prueba y, al terminar,
escribe la lista ``[{prueba, verifica, resultado}]`` de la spec ``salidas-guardadas``.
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


def pytest_configure(config):
    config.addinivalue_line("markers", "verifica(requisito): requisito (REQ-NNN) que verifica la prueba")
    ruta = config.getoption("--resultados")
    if ruta:
        config.pluginmanager.register(Registro(Path(ruta)), "req2model-registro")


def requisito_de(item) -> str | None:
    """El requisito del marcador ``verifica``, o ``None`` si falta o no tiene la forma REQ-NNN."""
    marcador = item.get_closest_marker("verifica")
    if marcador is None or len(marcador.args) != 1:
        return None
    valor = marcador.args[0]
    return valor if isinstance(valor, str) and REQUISITO.fullmatch(valor) else None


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
        self.pruebas[item.nodeid] = {"prueba": item.name, "verifica": requisito_de(item), "resultado": None}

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
        resultados += [{**e, "resultado": e["resultado"] or ERROR} for e in self.pruebas.values()]
        self.ruta.write_text(json.dumps(resultados, ensure_ascii=False), encoding="utf-8")
