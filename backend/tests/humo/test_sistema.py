"""Prueba de humo contra el sistema levantado con ``docker compose up --build --wait``.

Se ejecuta con ``pytest -m humo``. Las direcciones y credenciales se pueden cambiar
con variables de entorno; por defecto usan las de prueba de ``.env.example``.
"""

import os
import threading
import uuid

import httpx
import paho.mqtt.client as mqtt
import pytest

pytestmark = pytest.mark.humo

BACKEND = os.environ.get("HUMO_BACKEND_URL", "http://localhost:8000")
WEB = os.environ.get("HUMO_WEB_URL", "http://localhost:5173")
BROKER_HOST = os.environ.get("HUMO_BROKER_HOST", "localhost")
BROKER_PUERTO = int(os.environ.get("HUMO_BROKER_PUERTO", "1883"))
USUARIO = os.environ.get("MQTT_USUARIO", "req2model")
CONTRASENA = os.environ.get("MQTT_CONTRASENA", "req2model-prueba-local")
PRUEBAS_CONTRASENA = os.environ.get("MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local")
PLAZO = 5


def conectar(usuario: str | None, contrasena: str | None) -> tuple[mqtt.Client, mqtt.ReasonCode]:
    """Conecta con MQTT v5 y devuelve el cliente y el código del CONNACK."""
    cliente = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"humo-{uuid.uuid4().hex[:8]}",
        protocol=mqtt.MQTTv5,
    )
    if usuario is not None:
        cliente.username_pw_set(usuario, contrasena)
    conectado = threading.Event()
    resultado: dict[str, mqtt.ReasonCode] = {}

    def on_connect(_c, _u, _f, codigo, _p):
        resultado["codigo"] = codigo
        conectado.set()

    cliente.on_connect = on_connect
    cliente.connect(BROKER_HOST, BROKER_PUERTO)
    cliente.loop_start()
    assert conectado.wait(PLAZO), "el bróker no respondió al CONNECT"
    return cliente, resultado["codigo"]


def cerrar(cliente: mqtt.Client) -> None:
    cliente.disconnect()
    cliente.loop_stop()


def test_backend_salud() -> None:
    respuesta = httpx.get(f"{BACKEND}/api/salud", timeout=PLAZO)
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "ok"


def test_web_responde() -> None:
    respuesta = httpx.get(f"{WEB}/informe", timeout=PLAZO)
    assert respuesta.status_code == 200
    assert '<div id="root">' in respuesta.text


def test_web_reenvia_api_al_backend() -> None:
    respuesta = httpx.get(f"{WEB}/api/salud", timeout=PLAZO)
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "ok"


def test_broker_rechaza_sin_credenciales() -> None:
    cliente, codigo = conectar(None, None)
    cerrar(cliente)
    assert codigo.is_failure, f"el bróker aceptó una conexión anónima ({codigo})"


def test_broker_rechaza_contrasena_incorrecta() -> None:
    cliente, codigo = conectar(USUARIO, CONTRASENA + "-mala")
    cerrar(cliente)
    assert codigo.is_failure, f"el bróker aceptó una contraseña incorrecta ({codigo})"


def test_broker_acepta_credenciales_y_entrega_en_tema_permitido() -> None:
    cliente, codigo = conectar(USUARIO, CONTRASENA)
    try:
        assert not codigo.is_failure, f"el bróker rechazó las credenciales de prueba ({codigo})"
        tema = f"req2model/humo/{uuid.uuid4().hex[:8]}"
        recibido = threading.Event()
        cliente.on_message = lambda _c, _u, mensaje: recibido.set() if mensaje.payload == b"hola" else None
        suscrito = threading.Event()
        cliente.on_subscribe = lambda *_a: suscrito.set()
        cliente.subscribe(tema, qos=1)
        assert suscrito.wait(PLAZO)
        cliente.publish(tema, "hola", qos=1)
        assert recibido.wait(PLAZO), "no llegó el mensaje publicado en un tema permitido"
    finally:
        cerrar(cliente)


def publicar_y_confirmar(cliente: mqtt.Client, tema: str, carga: str) -> mqtt.ReasonCode:
    """Publica con QoS 1 y devuelve el código del PUBACK."""
    confirmado = threading.Event()
    resultado: dict[str, mqtt.ReasonCode] = {}

    def on_publish(_c, _u, _mid, codigo_pub, _p):
        resultado["codigo"] = codigo_pub
        confirmado.set()

    cliente.on_publish = on_publish
    cliente.publish(tema, carga, qos=1)
    assert confirmado.wait(PLAZO), "el bróker no confirmó la publicación"
    return resultado["codigo"]


def test_broker_deniega_publicacion_fuera_de_la_acl() -> None:
    cliente, codigo = conectar(USUARIO, CONTRASENA)
    try:
        assert not codigo.is_failure
        codigo_pub = publicar_y_confirmar(cliente, "fuera-de-acl/humo", "hola")
        assert codigo_pub.is_failure, "el bróker aceptó una publicación fuera de la ACL"
        assert codigo_pub.getName() == "Not authorized"
    finally:
        cerrar(cliente)


def test_pruebas_publica_ordenes_al_enchufe() -> None:
    cliente, codigo = conectar("pruebas", PRUEBAS_CONTRASENA)
    try:
        assert not codigo.is_failure, f"el bróker rechazó al usuario pruebas ({codigo})"
        codigo_pub = publicar_y_confirmar(cliente, "cmnd/enchufe/POWER", "")
        assert not codigo_pub.is_failure, f"el bróker denegó una orden del usuario pruebas ({codigo_pub})"
    finally:
        cerrar(cliente)


def test_pruebas_no_puede_suplantar_al_enchufe() -> None:
    cliente, codigo = conectar("pruebas", PRUEBAS_CONTRASENA)
    try:
        assert not codigo.is_failure
        codigo_pub = publicar_y_confirmar(cliente, "stat/enchufe/POWER", "ON")
        assert codigo_pub.getName() == "Not authorized", "el usuario pruebas publicó como el enchufe"
    finally:
        cerrar(cliente)


def test_enchufe_del_compose_esta_online_y_responde() -> None:
    cliente, codigo = conectar("pruebas", PRUEBAS_CONTRASENA)
    try:
        assert not codigo.is_failure
        recibidos: dict[str, threading.Event] = {"Online": threading.Event(), "ON": threading.Event()}

        def on_message(_c, _u, mensaje):
            carga = mensaje.payload.decode()
            if mensaje.topic == "tele/enchufe/LWT" and carga == "Online" and mensaje.retain:
                recibidos["Online"].set()
            if mensaje.topic == "stat/enchufe/POWER" and carga == "ON":
                recibidos["ON"].set()

        cliente.on_message = on_message
        suscrito = threading.Event()
        cliente.on_subscribe = lambda *_a: suscrito.set()
        cliente.subscribe([("tele/enchufe/LWT", 1), ("stat/enchufe/POWER", 1)])
        assert suscrito.wait(PLAZO)
        assert recibidos["Online"].wait(PLAZO), "tele/enchufe/LWT no tiene Online retenido"
        publicar_y_confirmar(cliente, "cmnd/enchufe/POWER", "ON")
        assert recibidos["ON"].wait(PLAZO), "el enchufe no confirmó la orden ON"
    finally:
        cerrar(cliente)
