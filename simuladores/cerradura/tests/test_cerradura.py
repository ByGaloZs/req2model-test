"""Comportamiento de la cerradura correcta contra el bróker, con el doble de las pruebas generadas."""

import json

import pytest

pytestmark = pytest.mark.broker

SET, STATE, AVAILABILITY = "cerradura/set", "cerradura/state", "cerradura/availability"


def orden(accion: str, codigo: str | None = "1234") -> str:
    return json.dumps({"action": accion, "code": codigo} if codigo is not None else {"action": accion})


def test_arranca_bloqueada_y_online_retenidos(arrancar_simulador, pruebas):
    arrancar_simulador()
    # Una suscripción cada vez: esperar() descarta los mensajes de otros temas.
    pruebas.suscribir(AVAILABILITY)
    disponible = pruebas.esperar(AVAILABILITY, "online", plazo=1)
    assert disponible and disponible[2], "online debe estar retenido"
    pruebas.suscribir(STATE)
    bloqueada = pruebas.esperar(STATE, "LOCKED", plazo=1)
    assert bloqueada and bloqueada[2], "el estado de arranque debe estar retenido"


@pytest.mark.parametrize(
    ("accion", "intermedio", "final", "previa"),
    [("UNLOCK", "UNLOCKING", "UNLOCKED", None), ("LOCK", "LOCKING", "LOCKED", "UNLOCK")],
)
def test_orden_publica_intermedio_y_final(arrancar_simulador, pruebas, accion, intermedio, final, previa):
    arrancar_simulador()
    pruebas.suscribir(STATE)
    assert pruebas.esperar(STATE, "LOCKED", plazo=1), "falta el estado de arranque retenido"
    if previa:
        pruebas.publicar(SET, orden(previa))
        assert pruebas.esperar(STATE, "UNLOCKED", plazo=3)
    pruebas.vaciar()
    enviado = pruebas.publicar(SET, orden(accion))
    primero = pruebas.esperar(STATE, plazo=1)
    assert primero and primero[1] == intermedio
    ultimo = pruebas.esperar(STATE, plazo=3)
    assert ultimo and ultimo[1] == final
    assert 0.8 <= ultimo[0] - enviado < 3, "el estado final debe llegar en menos de 3 s"
    pruebas.cliente.unsubscribe(STATE)
    pruebas.vaciar()
    pruebas.suscribir(STATE)
    retenido = pruebas.esperar(STATE, plazo=1)
    assert retenido and retenido[1:] == (final, True), "el estado final debe quedar retenido"


@pytest.mark.parametrize(
    "carga", [orden("UNLOCK", None), orden("UNLOCK", "0000"), orden("OPEN"), "UNLOCK", "no es json"]
)
def test_orden_ignorada_no_publica(arrancar_simulador, pruebas, carga):
    arrancar_simulador()
    pruebas.suscribir(STATE)
    pruebas.esperar(STATE, "LOCKED", plazo=1)
    pruebas.publicar(SET, carga)
    assert pruebas.esperar(STATE, plazo=2) is None, f"{carga!r} no debe cambiar el estado"


def test_offline_al_perder_la_conexion_y_online_al_volver(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(AVAILABILITY)
    assert pruebas.esperar(AVAILABILITY, "online", plazo=1)
    pruebas.publicar("sim/cerradura/control", "desconectar")
    assert pruebas.esperar(AVAILABILITY, "offline", plazo=2), "no llegó offline como última voluntad"
    assert pruebas.esperar(AVAILABILITY, "online", plazo=5), "no volvió a publicar online"


def test_offline_al_morir_el_proceso(arrancar_simulador, pruebas):
    simulador = arrancar_simulador()
    pruebas.suscribir(AVAILABILITY)
    assert pruebas.esperar(AVAILABILITY, "online", plazo=1)
    simulador.matar()
    assert pruebas.esperar(AVAILABILITY, "offline", plazo=3)


def test_restablecer_vuelve_a_bloqueada_y_cancela_el_movimiento(arrancar_simulador, pruebas):
    arrancar_simulador()
    pruebas.suscribir(STATE)
    pruebas.publicar(SET, orden("UNLOCK"))
    assert pruebas.esperar(STATE, "UNLOCKING", plazo=1)
    pruebas.publicar("sim/cerradura/control", "restablecer")
    assert pruebas.esperar(STATE, "LOCKED", plazo=1)
    assert pruebas.esperar(STATE, plazo=1.5) is None, "restablecer debe cancelar el UNLOCKED pendiente"
