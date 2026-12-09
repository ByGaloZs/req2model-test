"""Requisito "Estado inicial de cada prueba" (cambio ``restablece-simulador``), sin red.

Las pruebas apuntan a un puerto donde no hay bróker: si la ejecución intenta restablecer el
simulador, no lo consigue y cada prueba cuenta como ``error``. Así se comprueba cuándo se
activa y que un fallo al restablecer no se confunde con una prueba que falla. Al final, con un
cliente y un simulador falsos, se comprueba cómo se confirma el restablecimiento. El
restablecimiento real contra el bróker lo comprueban las pruebas del simulador y la
ejecución de las corridas guardadas.
"""

import queue
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from datos_ejemplo import HERRAMIENTA, copiar_datos

from req2model.ejecucion.__main__ import main
from req2model.ejecucion.corridas import carpeta_de
from req2model.ejecucion.ejecutar import VARIABLE_RESTABLECER, dispositivo_de, ejecutar
from req2model.ejecucion import restablecer
from req2model.ejecucion.restablecer import Restablecedor

SIN_BROKER = {"MQTT_HOST": "127.0.0.1", "MQTT_PUERTO": "9"}
DESACTIVADO = ["pasa", "pasa", "falla"]
SIN_RESTABLECER = ["error", "error", "error"]


@pytest.fixture
def raiz(tmp_path) -> Path:
    return copiar_datos(tmp_path)


@pytest.fixture(autouse=True)
def _sin_broker(monkeypatch):
    monkeypatch.delenv(VARIABLE_RESTABLECER, raising=False)
    for nombre, valor in SIN_BROKER.items():
        monkeypatch.setenv(nombre, valor)


def _resultados(ejecucion) -> list[str]:
    return [r["resultado"] for r in ejecucion.resultados]


def test_por_defecto_no_restablece(raiz):
    assert _resultados(ejecutar(carpeta_de(HERRAMIENTA, raiz))) == DESACTIVADO


def test_un_fallo_al_restablecer_es_error_y_no_falla(raiz):
    ejecucion = ejecutar(carpeta_de(HERRAMIENTA, raiz), restablecer=True)
    assert _resultados(ejecucion) == SIN_RESTABLECER
    assert "ConnectionRefusedError" in ejecucion.registro or "SimuladorNoRestablecido" in ejecucion.registro


def test_la_variable_de_entorno_lo_activa(raiz, monkeypatch):
    monkeypatch.setenv(VARIABLE_RESTABLECER, "1")
    assert _resultados(ejecutar(carpeta_de(HERRAMIENTA, raiz))) == SIN_RESTABLECER


def test_el_parametro_manda_sobre_la_variable(raiz, monkeypatch):
    monkeypatch.setenv(VARIABLE_RESTABLECER, "1")
    assert _resultados(ejecutar(carpeta_de(HERRAMIENTA, raiz), restablecer=False)) == DESACTIVADO


def test_la_orden_con_restablecer(raiz, capsys):
    assert main([HERRAMIENTA, "--raiz", str(raiz), "--restablecer"]) == 0
    assert "3 error" in capsys.readouterr().out


# --- Confirmación del restablecimiento, sin red -----------------------------------------


class SimuladorFalso:
    """Lo mínimo del enchufe para restablecer: relé, ``TelePeriod`` y, si se pide, E06."""

    def __init__(self, errores=(), responde=True):
        self.errores, self.responde = set(errores), responde
        self.encendido, self.teleperiod = True, 30
        self.recibidos: list[tuple[str, str]] = []

    def recibir(self, tema: str, carga: str) -> list[tuple[str, str]]:
        self.recibidos.append((tema, carga))
        if not self.responde:
            return []
        if tema == "sim/enchufe/control" and carga == "restablecer":
            self.encendido, self.teleperiod = False, 10
        elif tema == "cmnd/enchufe/POWER" and carga == "":
            if "E06" in self.errores:
                self.encendido = not self.encendido
            estado = "ON" if self.encendido else "OFF"
            return [("stat/enchufe/RESULT", f'{{"POWER":"{estado}"}}'), ("stat/enchufe/POWER", estado)]
        elif tema == "cmnd/enchufe/TelePeriod" and carga == "":
            return [("stat/enchufe/RESULT", f'{{"TelePeriod":{self.teleperiod}}}')]
        return []


class ClienteFalso:
    """Sustituye al cliente paho: entrega al ``Restablecedor`` lo que respondería el simulador."""

    def __init__(self, simulador: SimuladorFalso):
        self.simulador, self.restablecedor = simulador, None

    def publish(self, tema, carga, qos=0):
        for tema_respuesta, respuesta in self.simulador.recibir(tema, carga):
            mensaje = SimpleNamespace(topic=tema_respuesta, payload=respuesta.encode())
            self.restablecedor._al_recibir(None, None, mensaje)
        return SimpleNamespace(wait_for_publish=lambda _plazo: None)


def restablecedor_con(simulador, dispositivo: str = "enchufe") -> Restablecedor:
    """Un ``Restablecedor`` sin bróker, con el simulador ya conectado."""
    restablecedor = Restablecedor.__new__(Restablecedor)
    restablecedor.banco = restablecer.BANCOS[dispositivo]
    restablecedor.lwt = restablecedor.banco.conectado
    restablecedor._cambio_lwt = threading.Condition()
    restablecedor._resultado = queue.Queue()
    restablecedor.cliente = ClienteFalso(simulador)
    restablecedor.cliente.restablecedor = restablecedor
    return restablecedor


@pytest.mark.parametrize("errores", [(), ("E06",)], ids=["correcto", "E06"])
def test_restablece_sin_consultar_power(errores):
    """Con E06 la consulta de POWER conmuta el relé: la confirmación no puede depender de ella."""
    simulador = SimuladorFalso(errores)
    restablecedor_con(simulador).restablecer()
    assert simulador.encendido is False and simulador.teleperiod == 10
    assert ("cmnd/enchufe/POWER", "") not in simulador.recibidos
    assert simulador.recibidos == [("sim/enchufe/control", "restablecer"), ("cmnd/enchufe/TelePeriod", "")]


def test_sin_confirmacion_no_se_restablece(monkeypatch):
    monkeypatch.setattr(restablecer, "PLAZO_RESPUESTA_S", 0.05)
    simulador = SimuladorFalso(responde=False)
    with pytest.raises(restablecer.SimuladorNoRestablecido):
        restablecedor_con(simulador).restablecer()
    assert len(simulador.recibidos) == 2 * restablecer.INTENTOS


@pytest.mark.parametrize(
    ("carga", "esperado"),
    [('{"TelePeriod":10}', True), ('{"TelePeriod": 10}', True), ('{"TelePeriod":30}', False),
     ('{"POWER":"OFF"}', False), ("OFF", False), ("", False)],
)
def test_es_arranque(carga, esperado):
    assert restablecer.es_arranque(carga) is esperado


# --- Restablecimiento de la cerradura, sin red -------------------------------------------


class CerraduraFalsa:
    """Lo mínimo de la cerradura: ``restablecer`` la bloquea y publica ``LOCKED``."""

    def __init__(self, responde=True, atrasado=None):
        self.responde, self.bloqueada = responde, False
        # Un estado final de una orden anterior que llega justo antes de restablecer.
        self.atrasado = atrasado
        self.recibidos: list[tuple[str, str]] = []

    def recibir(self, tema: str, carga: str) -> list[tuple[str, str]]:
        self.recibidos.append((tema, carga))
        respuestas = []
        if self.atrasado:
            respuestas.append(("cerradura/state", self.atrasado))
            self.atrasado = None
        if self.responde and tema == "sim/cerradura/control" and carga == "restablecer":
            self.bloqueada = True
            respuestas.append(("cerradura/state", "LOCKED"))
        return respuestas


def test_restablece_la_cerradura():
    cerradura = CerraduraFalsa()
    restablecedor_con(cerradura, "cerradura").restablecer()
    assert cerradura.bloqueada is True
    assert cerradura.recibidos == [("sim/cerradura/control", "restablecer")] * 2


@pytest.mark.parametrize("atrasado", ["LOCKED", "UNLOCKED", "LOCKING"])
def test_un_estado_atrasado_no_confirma_la_cerradura(atrasado):
    """Con un estado de una orden anterior en vuelo, se sigue esperando el de ``restablecer``."""
    cerradura = CerraduraFalsa(atrasado=atrasado)
    restablecedor = restablecedor_con(cerradura, "cerradura")
    restablecedor.restablecer()
    assert cerradura.bloqueada is True
    # Se han consumido las dos confirmaciones que pide el banco; sobra a lo sumo una.
    assert restablecedor._resultado.qsize() <= 1


def test_sin_confirmacion_no_se_restablece_la_cerradura(monkeypatch):
    monkeypatch.setattr(restablecer, "PLAZO_RESPUESTA_S", 0.05)
    cerradura = CerraduraFalsa(responde=False)
    with pytest.raises(restablecer.SimuladorNoRestablecido):
        restablecedor_con(cerradura, "cerradura").restablecer()
    assert len(cerradura.recibidos) == 2 * restablecer.INTENTOS


def test_dispositivo_desconocido():
    with pytest.raises(restablecer.SimuladorNoRestablecido, match="tostadora"):
        Restablecedor("tostadora")


def test_el_dispositivo_sale_de_meta_json(raiz):
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    assert dispositivo_de(carpeta) == "enchufe"
    meta = carpeta / "meta.json"
    meta.write_text(meta.read_text(encoding="utf-8").replace('"enchufe"', '"cerradura"', 1), encoding="utf-8")
    assert dispositivo_de(carpeta) == "cerradura"
    meta.unlink()
    assert dispositivo_de(carpeta) == "enchufe"


def test_la_ejecucion_pasa_el_dispositivo_al_plugin(raiz):
    """Sin bróker no se restablece, pero el registro dice qué simulador se intentó."""
    carpeta = carpeta_de(HERRAMIENTA, raiz)
    meta = carpeta / "meta.json"
    meta.write_text(meta.read_text(encoding="utf-8").replace('"enchufe"', '"tostadora"', 1), encoding="utf-8")
    ejecucion = ejecutar(carpeta, restablecer=True)
    assert _resultados(ejecucion) == SIN_RESTABLECER
    assert "tostadora" in ejecucion.registro
