"""Pruebas unitarias de la biblioteca de pasos MQTT contra el bróker en memoria."""

from __future__ import annotations

import pytest
from broker_memoria import BrokerMemoria

from req2model.transformacion import pasos


def test_publicar_y_esperar_mensaje_pasan():
    broker = BrokerMemoria()
    with pasos.abrir_sesion(["stat/enchufe/POWER"], fabrica_cliente=broker.fabrica()) as sesion:
        pasos.publicar(sesion, "cmnd/enchufe/POWER", "ON")
        broker.publicar("enchufe", "stat/enchufe/POWER", "ON")
        recibido = pasos.esperar_mensaje(sesion, "stat/enchufe/POWER", "ON", plazo_ms=200)
        assert recibido == "ON"


def test_publicar_fuera_de_acl_falla():
    broker = BrokerMemoria()
    with pasos.abrir_sesion(fabrica_cliente=broker.fabrica()) as sesion:
        with pytest.raises(AssertionError, match="denegó"):
            pasos.publicar(sesion, "stat/enchufe/POWER", "ON")


def test_esperar_mensaje_falla_si_no_llega_o_difiere():
    broker = BrokerMemoria()
    with pasos.abrir_sesion(["stat/enchufe/POWER"], fabrica_cliente=broker.fabrica()) as sesion:
        with pytest.raises(AssertionError, match="No llegó"):
            pasos.esperar_mensaje(sesion, "stat/enchufe/POWER", "ON", plazo_ms=20)

        broker.publicar("enchufe", "stat/enchufe/POWER", "OFF")
        with pytest.raises(AssertionError, match="esperaba 'ON'"):
            pasos.esperar_mensaje(sesion, "stat/enchufe/POWER", "ON", plazo_ms=20)


def test_no_llega_mensaje_pasa_y_falla():
    broker = BrokerMemoria()
    with pasos.abrir_sesion(["stat/enchufe/POWER"], fabrica_cliente=broker.fabrica()) as sesion:
        pasos.no_llega_mensaje(sesion, "stat/enchufe/POWER", durante_ms=20)

        broker.publicar("enchufe", "stat/enchufe/POWER", "ON")
        with pytest.raises(AssertionError, match="No debía llegar"):
            pasos.no_llega_mensaje(sesion, "stat/enchufe/POWER", durante_ms=20)


def test_comparar_contenido_pasa_y_falla():
    broker = BrokerMemoria()
    with pasos.abrir_sesion(["tele/enchufe/STATE"], fabrica_cliente=broker.fabrica()) as sesion:
        with pytest.raises(AssertionError, match="mensaje previo"):
            pasos.comparar_contenido(sesion, "tele/enchufe/STATE", [{"igual": "ON"}])

        broker.publicar(
            "enchufe",
            "tele/enchufe/STATE",
            '{"POWER":"ON","UptimeSec":12,"Wifi":{"RSSI":-55},"Time":"2026-12-06T12:00:00"}',
        )
        pasos.esperar_mensaje(sesion, "tele/enchufe/STATE", plazo_ms=100)
        pasos.comparar_contenido(
            sesion,
            "tele/enchufe/STATE",
            [
                {"campo": "POWER", "uno_de": ["ON", "OFF"]},
                {"campo": "UptimeSec", "minimo": 0, "maximo": 100},
                {"campo": "Wifi.RSSI", "igual": -55},
                {"campo": "Time", "formato": r"^\d{4}-\d{2}-\d{2}T"},
            ],
        )

        with pytest.raises(AssertionError, match="mínimo"):
            pasos.comparar_contenido(sesion, "tele/enchufe/STATE", [{"campo": "UptimeSec", "minimo": 50}])
        with pytest.raises(AssertionError, match="formato"):
            pasos.comparar_contenido(sesion, "tele/enchufe/STATE", [{"campo": "POWER", "formato": r"^\d+$"}])
        # Verdadero booleano no debe igualar a 1 entero.
        broker.publicar("enchufe", "tele/enchufe/STATE", '{"POWER":true}')
        pasos.esperar_mensaje(sesion, "tele/enchufe/STATE", plazo_ms=100)
        with pytest.raises(AssertionError):
            pasos.comparar_contenido(sesion, "tele/enchufe/STATE", [{"campo": "POWER", "igual": 1}])


def test_periodicidad_pasa_y_falla():
    reloj_valor = [0.0]

    def reloj() -> float:
        return reloj_valor[0]

    broker = BrokerMemoria(reloj=reloj)
    with pasos.abrir_sesion(["tele/enchufe/STATE"], fabrica_cliente=broker.fabrica(), reloj=reloj) as sesion:
        for t in (0.0, 1.0, 2.0):
            reloj_valor[0] = t
            broker.publicar("enchufe", "tele/enchufe/STATE", '{"POWER":"ON"}')
        pasos.periodicidad(sesion, "tele/enchufe/STATE", periodo_ms=1000, tolerancia_ms=100, repeticiones=3)

        for t in (0.0, 1.0, 2.5):
            reloj_valor[0] = t
            broker.publicar("enchufe", "tele/enchufe/STATE", '{"POWER":"ON"}')
        with pytest.raises(AssertionError, match="fuera de rango"):
            pasos.periodicidad(sesion, "tele/enchufe/STATE", periodo_ms=1000, tolerancia_ms=100, repeticiones=3)


def test_last_will_pasa_y_falla():
    broker = BrokerMemoria()

    def simular_desconexion(tema: str, carga: str, _ret: bool) -> None:
        if tema == "sim/enchufe/control" and carga == "desconectar":
            broker.publicar("enchufe", "tele/enchufe/LWT", "Offline", retenido=True)

    broker.registrar_observador(simular_desconexion)
    with pasos.abrir_sesion(["tele/enchufe/LWT"], fabrica_cliente=broker.fabrica()) as sesion:
        pasos.last_will(sesion, "enchufe", "tele/enchufe/LWT", "Offline", plazo_ms=200)

    broker_sin_lwt = BrokerMemoria()
    with pasos.abrir_sesion(["tele/enchufe/LWT"], fabrica_cliente=broker_sin_lwt.fabrica()) as sesion:
        with pytest.raises(AssertionError, match="Offline"):
            pasos.last_will(sesion, "enchufe", "tele/enchufe/LWT", "Offline", plazo_ms=20)


def test_conectar_sin_credenciales_pasa_y_falla():
    broker_seguro = BrokerMemoria(permitir_anonimos=False)
    with pasos.abrir_sesion(fabrica_cliente=broker_seguro.fabrica()) as sesion:
        pasos.conectar_sin_credenciales(sesion)

    broker_abierto = BrokerMemoria(permitir_anonimos=True)
    with pasos.abrir_sesion(fabrica_cliente=broker_abierto.fabrica()) as sesion:
        with pytest.raises(AssertionError, match="sin credenciales"):
            pasos.conectar_sin_credenciales(sesion)


def test_publicar_no_permitido_pasa_y_falla():
    broker_acl = BrokerMemoria()
    with pasos.abrir_sesion(fabrica_cliente=broker_acl.fabrica()) as sesion:
        pasos.publicar_no_permitido(sesion, "stat/enchufe/POWER", "ON")

    broker_sin_acl = BrokerMemoria(acl_escritura={"pruebas": ("cmnd/", "stat/")})
    with pasos.abrir_sesion(fabrica_cliente=broker_sin_acl.fabrica()) as sesion:
        with pytest.raises(AssertionError, match="permitió publicar"):
            pasos.publicar_no_permitido(sesion, "stat/enchufe/POWER", "ON")
