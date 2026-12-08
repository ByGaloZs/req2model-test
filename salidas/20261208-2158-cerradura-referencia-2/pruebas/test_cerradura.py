import json
import os
import threading
import time

import paho.mqtt.client as mqtt
import pytest


HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get("MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local")
CODIGO = "1234"


def conectar(usuario="pruebas", contrasena=CONTRASENA):
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if usuario is not None:
        cliente.username_pw_set(usuario, contrasena)
    cliente.connect(HOST, PUERTO, keepalive=30)
    cliente.loop_start()
    return cliente


def publicar(cliente, tema, carga, retain=False):
    info = cliente.publish(tema, carga, qos=1, retain=retain)
    info.wait_for_publish(timeout=3)
    assert info.is_published(), f"no se publicó en {tema}"


def vigilar(tema, timeout=3):
    cliente = conectar()
    mensajes = []
    mutex = threading.Lock()
    recibido = threading.Event()

    def al_recibir(_cliente, _userdata, mensaje):
        with mutex:
            mensajes.append(
                (mensaje.payload.decode(), mensaje.retain, time.monotonic())
            )
        recibido.set()

    cliente.on_message = al_recibir
    cliente.subscribe(tema, qos=1)
    assert recibido.wait(timeout), f"no llegó el mensaje retenido de {tema}"

    with mutex:
        iniciales = list(mensajes)
        mensajes.clear()
        recibido.clear()

    return cliente, mensajes, mutex, recibido, iniciales


def esperar_carga(mensajes, mutex, carga, timeout=3):
    fin = time.monotonic() + timeout
    while time.monotonic() < fin:
        with mutex:
            if any(m[0] == carga for m in mensajes):
                return
        time.sleep(0.02)
    raise AssertionError(f"no llegó {carga!r} en {timeout} s")


def establecer_estado(estado):
    """Deja la cerradura en el estado indicado antes de la prueba."""
    cliente, mensajes, mutex, recibido, iniciales = vigilar("cerradura/state")
    try:
        actual = iniciales[-1][0]
        if actual == estado:
            return

        accion = "LOCK" if estado == "LOCKED" else "UNLOCK"
        publicar(
            cliente,
            "cerradura/set",
            json.dumps({"action": accion, "code": CODIGO}),
        )
        esperar_carga(mensajes, mutex, estado, timeout=3)
    finally:
        cliente.loop_stop()
        cliente.disconnect()


def iniciar_transicion(accion, final):
    cliente, mensajes, mutex, recibido, iniciales = vigilar("cerradura/state")
    marca = time.monotonic()
    publicar(
        cliente,
        "cerradura/set",
        json.dumps({"action": accion, "code": CODIGO}),
    )
    esperar_carga(mensajes, mutex, final, timeout=3)
    with mutex:
        cargas = [m[0] for m in mensajes]
        tiempo_final = next(t for c, _r, t in mensajes if c == final)
    return cliente, cargas, tiempo_final - marca


@pytest.mark.verifica("REQ-001")
def test_lock_autorizado_publica_locked_en_menos_de_3_segundos():
    establecer_estado("UNLOCKED")
    cliente, cargas, duracion = iniciar_transicion("LOCK", "LOCKED")
    try:
        assert duracion < 3.0, f"LOCKED llegó tras {duracion:.2f} s"
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-002")
def test_unlock_autorizado_publica_unlocked_en_menos_de_3_segundos():
    establecer_estado("LOCKED")
    cliente, cargas, duracion = iniciar_transicion("UNLOCK", "UNLOCKED")
    try:
        assert duracion < 3.0, f"UNLOCKED llegó tras {duracion:.2f} s"
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-003")
def test_publica_estados_intermedios_antes_de_los_finales():
    establecer_estado("UNLOCKED")
    cliente, lock_cargas, _ = iniciar_transicion("LOCK", "LOCKED")
    cliente.loop_stop()
    cliente.disconnect()

    assert "LOCKING" in lock_cargas
    assert lock_cargas.index("LOCKING") < lock_cargas.index("LOCKED")

    establecer_estado("LOCKED")
    cliente, unlock_cargas, _ = iniciar_transicion("UNLOCK", "UNLOCKED")
    try:
        assert "UNLOCKING" in unlock_cargas
        assert unlock_cargas.index("UNLOCKING") < unlock_cargas.index("UNLOCKED")
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-004")
def test_state_se_entrega_retenido_a_un_suscriptor_tardio():
    cliente, _, _, _, iniciales = vigilar("cerradura/state")
    try:
        assert iniciales[-1][0] in {"LOCKED", "UNLOCKED"}
        assert iniciales[-1][1] is True
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-005")
def test_availability_entrega_online_retenido():
    cliente, _, _, _, iniciales = vigilar("cerradura/availability")
    try:
        assert iniciales[-1][0] == "online"
        assert iniciales[-1][1] is True
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-006")
def test_desconexion_abrupta_publica_offline_y_luego_online():
    cliente, mensajes, mutex, recibido, iniciales = vigilar(
        "cerradura/availability"
    )
    try:
        assert iniciales[-1][0] == "online"
        publicar(cliente, "sim/cerradura/control", "desconectar")

        esperar_carga(mensajes, mutex, "offline", timeout=5)
        esperar_carga(mensajes, mutex, "online", timeout=10)
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-007")
def test_accion_desconocida_no_publica_ni_cambia_el_estado():
    cliente, mensajes, mutex, recibido, iniciales = vigilar("cerradura/state")
    estado_inicial = iniciales[-1][0]
    try:
        publicar(
            cliente,
            "cerradura/set",
            json.dumps({"action": "JIMMY", "code": CODIGO}),
        )
        time.sleep(1.3)

        with mutex:
            assert mensajes == [], f"se publicó un estado inesperado: {mensajes}"
    finally:
        cliente.loop_stop()
        cliente.disconnect()

    verificador, _, _, _, estado_actual = vigilar("cerradura/state")
    try:
        assert estado_actual[-1][0] == estado_inicial
    finally:
        verificador.loop_stop()
        verificador.disconnect()


@pytest.mark.verifica("REQ-008")
@pytest.mark.parametrize(
    "orden",
    [
        {"action": "LOCK"},
        {"action": "LOCK", "code": "0000"},
    ],
)
def test_codigo_ausente_o_incorrecto_no_publica_ni_cambia_estado(orden):
    cliente, mensajes, mutex, recibido, iniciales = vigilar("cerradura/state")
    estado_inicial = iniciales[-1][0]
    try:
        publicar(cliente, "cerradura/set", json.dumps(orden))
        time.sleep(1.3)

        with mutex:
            assert mensajes == [], f"se publicó un estado inesperado: {mensajes}"
    finally:
        cliente.loop_stop()
        cliente.disconnect()

    verificador, _, _, _, estado_actual = vigilar("cerradura/state")
    try:
        assert estado_actual[-1][0] == estado_inicial
    finally:
        verificador.loop_stop()
        verificador.disconnect()


@pytest.mark.verifica("REQ-009")
def test_broker_rechaza_conexion_sin_credenciales():
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    resultado = []
    conectado = threading.Event()

    def al_conectar(_cliente, _userdata, _flags, razon, _propiedades):
        resultado.append(razon)
        conectado.set()

    cliente.on_connect = al_conectar
    try:
        cliente.connect(HOST, PUERTO, keepalive=10)
        cliente.loop_start()
        assert conectado.wait(3), "el bróker no respondió al intento anónimo"
        razon = resultado[0]
        assert razon.is_failure, f"el bróker aceptó una conexión anónima: {razon}"
    finally:
        cliente.loop_stop()
        try:
            cliente.disconnect()
        except Exception:
            pass


@pytest.mark.verifica("REQ-010")
@pytest.mark.parametrize("tema", ["cerradura/state", "cerradura/availability"])
def test_usuario_pruebas_no_puede_publicar_en_temas_protegidos(tema):
    monitor, mensajes, mutex, recibido, iniciales = vigilar(tema)
    emisor = conectar()
    try:
        publicar(emisor, tema, "PUBLICACION_NO_AUTORIZADA", retain=False)
        time.sleep(0.8)

        with mutex:
            assert not any(
                carga == "PUBLICACION_NO_AUTORIZADA"
                for carga, _retain, _tiempo in mensajes
            ), f"se aceptó una publicación no autorizada en {tema}"
    finally:
        emisor.loop_stop()
        emisor.disconnect()
        monitor.loop_stop()
        monitor.disconnect()
