import json
import os
import re
import threading
import time
import uuid
from datetime import datetime

import paho.mqtt.client as mqtt
import pytest


HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get(
    "MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local"
)

TOPIC_POWER_CMD = "cmnd/enchufe/POWER"
TOPIC_PERIOD_CMD = "cmnd/enchufe/TelePeriod"
TOPIC_POWER = "stat/enchufe/POWER"
TOPIC_RESULT = "stat/enchufe/RESULT"
TOPIC_STATE = "tele/enchufe/STATE"
TOPIC_LWT = "tele/enchufe/LWT"


def _es_fallo(reason_code):
    if hasattr(reason_code, "is_failure"):
        return reason_code.is_failure
    return reason_code != 0


class Captura:
    def __init__(self):
        self.lock = threading.Lock()
        self.mensajes = []
        self.subscripciones_confirmadas = set()

    def al_recibir(self, _cliente, _usuario, mensaje):
        registro = (
            mensaje.topic,
            mensaje.payload.decode("utf-8", errors="replace"),
            mensaje.retain,
            time.monotonic(),
        )
        with self.lock:
            self.mensajes.append(registro)

    def al_suscribir(self, _cliente, _usuario, mid, _reason_codes, _props):
        with self.lock:
            self.subscripciones_confirmadas.add(mid)

    def longitud(self):
        with self.lock:
            return len(self.mensajes)

    def suscribir_y_esperar(self, cliente, tema, timeout=4.0):
        rc, mid = cliente.subscribe(tema, qos=1)
        assert rc == mqtt.MQTT_ERR_SUCCESS, f"falló la suscripción a {tema}"

        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            with self.lock:
                if mid in self.subscripciones_confirmadas:
                    return
            time.sleep(0.02)
        pytest.fail(f"no llegó el SUBACK para {tema}")

    def esperar(self, predicado, timeout=3.0, desde=0):
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            with self.lock:
                candidatos = list(self.mensajes[desde:])
            for mensaje in candidatos:
                if predicado(mensaje):
                    return mensaje
            time.sleep(0.02)
        return None

    def coincidentes(self, predicado, desde=0):
        with self.lock:
            candidatos = list(self.mensajes[desde:])
        return [mensaje for mensaje in candidatos if predicado(mensaje)]


def conectar():
    captura = Captura()
    conectado = threading.Event()
    resultado = {}

    cliente = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"pruebas-{uuid.uuid4().hex}",
        protocol=mqtt.MQTTv311,
    )
    cliente.username_pw_set("pruebas", CONTRASENA)
    cliente.on_message = captura.al_recibir
    cliente.on_subscribe = captura.al_suscribir

    def al_conectar(_cliente, _usuario, _flags, reason_code, _props):
        resultado["reason_code"] = reason_code
        conectado.set()

    cliente.on_connect = al_conectar
    cliente.connect(HOST, PUERTO, keepalive=15)
    cliente.loop_start()

    if not conectado.wait(5.0):
        cliente.loop_stop()
        cliente.disconnect()
        pytest.fail("el bróker no confirmó la conexión MQTT")
    if _es_fallo(resultado["reason_code"]):
        cliente.loop_stop()
        cliente.disconnect()
        pytest.fail(f"el bróker rechazó al usuario pruebas: {resultado['reason_code']}")

    return cliente, captura


def desconectar(cliente):
    try:
        cliente.disconnect()
    finally:
        cliente.loop_stop()


def publicar(cliente, tema, carga, qos=1):
    info = cliente.publish(tema, payload=carga, qos=qos, retain=False)
    assert info.rc == mqtt.MQTT_ERR_SUCCESS, f"no se pudo publicar en {tema}"


def _esperar_mensaje(captura, tema, desde, timeout=3.0, payload=None):
    return captura.esperar(
        lambda m: m[0] == tema and (payload is None or m[1] == payload),
        timeout=timeout,
        desde=desde,
    )


def _json_en_mensaje(mensaje):
    assert mensaje is not None, "no llegó el mensaje JSON esperado"
    try:
        return json.loads(mensaje[1])
    except json.JSONDecodeError as exc:
        pytest.fail(f"JSON no válido en {mensaje[0]}: {exc}")


def _establecer_periodo(cliente, captura, periodo, timeout=3.0):
    desde = captura.longitud()
    publicar(cliente, TOPIC_PERIOD_CMD, str(periodo))
    mensaje = captura.esperar(
        lambda m: (
            m[0] == TOPIC_RESULT
            and _contiene_json(m[1], "TelePeriod", periodo)
        ),
        timeout=timeout,
        desde=desde,
    )
    return mensaje


def _contiene_json(carga, clave, valor):
    try:
        return json.loads(carga).get(clave) == valor
    except (json.JSONDecodeError, AttributeError):
        return False


def _publicar_sin_credenciales_y_comprobar_rechazo():
    conectado = threading.Event()
    resultado = {}
    cliente = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"anonimo-{uuid.uuid4().hex}",
        protocol=mqtt.MQTTv311,
    )

    def al_conectar(_cliente, _usuario, _flags, reason_code, _props):
        resultado["reason_code"] = reason_code
        conectado.set()

    cliente.on_connect = al_conectar
    cliente.connect(HOST, PUERTO, keepalive=5)
    cliente.loop_start()
    try:
        assert conectado.wait(4.0), "no se recibió respuesta de conexión del bróker"
        assert _es_fallo(resultado["reason_code"]), (
            "el bróker aceptó una conexión sin credenciales"
        )
    finally:
        cliente.disconnect()
        cliente.loop_stop()


@pytest.mark.verifica("REQ-001")
def test_on_se_confirma_en_menos_de_un_segundo():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_POWER)
        desde = captura.longitud()
        inicio = time.monotonic()
        publicar(cliente, TOPIC_POWER_CMD, "ON")
        mensaje = _esperar_mensaje(
            captura, TOPIC_POWER, desde, timeout=0.95, payload="ON"
        )
        assert mensaje is not None, "no llegó ON a stat/enchufe/POWER en menos de 1 s"
        assert mensaje[3] - inicio < 1.0
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-002")
def test_state_se_publica_con_el_periodo_y_power():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_STATE)
        assert _establecer_periodo(cliente, captura, 10) is not None

        desde = captura.longitud()
        primero = captura.esperar(
            lambda m: m[0] == TOPIC_STATE, timeout=13.0, desde=desde
        )
        assert primero is not None, "no llegó telemetría STATE"
        segundo = captura.esperar(
            lambda m: m[0] == TOPIC_STATE and m[3] > primero[3],
            timeout=13.0,
            desde=desde,
        )
        assert segundo is not None, "no llegó el siguiente mensaje STATE"
        intervalo = segundo[3] - primero[3]
        assert 8.0 <= intervalo <= 13.5, (
            f"intervalo de telemetría inesperado: {intervalo:.2f} s"
        )

        for mensaje in (primero, segundo):
            datos = _json_en_mensaje(mensaje)
            assert datos.get("POWER") in ("ON", "OFF")
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-003")
def test_el_broker_rechaza_conexiones_sin_credenciales():
    _publicar_sin_credenciales_y_comprobar_rechazo()


@pytest.mark.verifica("REQ-005")
def test_off_apaga_y_confirma_el_estado():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_POWER)
        desde = captura.longitud()
        publicar(cliente, TOPIC_POWER_CMD, "OFF")
        mensaje = _esperar_mensaje(
            captura, TOPIC_POWER, desde, timeout=2.0, payload="OFF"
        )
        assert mensaje is not None, "no se confirmó OFF en stat/enchufe/POWER"
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-006")
def test_toggle_cambia_al_estado_contrario():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_POWER)

        desde = captura.longitud()
        publicar(cliente, TOPIC_POWER_CMD, b"")
        consulta = _esperar_mensaje(captura, TOPIC_POWER, desde, payload=None)
        assert consulta is not None, "no se pudo consultar el estado inicial"
        estado_inicial = consulta[1]
        assert estado_inicial in ("ON", "OFF")

        desde = captura.longitud()
        publicar(cliente, TOPIC_POWER_CMD, "TOGGLE")
        esperado = "OFF" if estado_inicial == "ON" else "ON"
        resultado = _esperar_mensaje(
            captura, TOPIC_POWER, desde, timeout=2.0, payload=esperado
        )
        assert resultado is not None, f"TOGGLE no confirmó {esperado}"
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-007")
def test_las_cargas_uno_y_cero_equivalen_a_on_y_off():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_POWER)

        desde = captura.longitud()
        publicar(cliente, TOPIC_POWER_CMD, "1")
        on = _esperar_mensaje(captura, TOPIC_POWER, desde, payload="ON")
        assert on is not None, "la carga 1 no encendió el enchufe"

        desde = captura.longitud()
        publicar(cliente, TOPIC_POWER_CMD, "0")
        off = _esperar_mensaje(captura, TOPIC_POWER, desde, payload="OFF")
        assert off is not None, "la carga 0 no apagó el enchufe"
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-008")
def test_las_ordenes_de_potencia_publican_result_con_power():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_RESULT)

        for orden, estado in (("ON", "ON"), ("OFF", "OFF")):
            desde = captura.longitud()
            publicar(cliente, TOPIC_POWER_CMD, orden)
            resultado = captura.esperar(
                lambda m: (
                    m[0] == TOPIC_RESULT
                    and _contiene_json(m[1], "POWER", estado)
                ),
                timeout=2.0,
                desde=desde,
            )
            assert resultado is not None, (
                f"{orden} no produjo RESULT con POWER={estado}"
            )
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-009")
def test_carga_vacia_consulta_el_estado_sin_cambiarlo():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_POWER)

        desde = captura.longitud()
        publicar(cliente, TOPIC_POWER_CMD, "OFF")
        apagado = _esperar_mensaje(
            captura, TOPIC_POWER, desde, payload="OFF"
        )
        assert apagado is not None, "no se pudo establecer el estado OFF"

        desde = captura.longitud()
        publicar(cliente, TOPIC_POWER_CMD, b"")
        consulta = _esperar_mensaje(
            captura, TOPIC_POWER, desde, timeout=2.0, payload="OFF"
        )
        assert consulta is not None, "la consulta vacía no informó OFF"
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-010")
def test_teleperiod_valido_se_adopta_y_se_confirma():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_RESULT)
        resultado = _establecer_periodo(cliente, captura, 30)
        assert resultado is not None, "no se confirmó TelePeriod=30"
        assert _json_en_mensaje(resultado).get("TelePeriod") == 30
    finally:
        # Restaurar el periodo rápido del banco, incluso si falla la comprobación.
        try:
            _establecer_periodo(cliente, captura, 10, timeout=2.0)
        finally:
            desconectar(cliente)


@pytest.mark.verifica("REQ-011")
def test_state_incluye_hora_y_tiempos_de_actividad():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_STATE)
        mensaje = captura.esperar(
            lambda m: m[0] == TOPIC_STATE, timeout=12.0
        )
        assert mensaje is not None, "no llegó telemetría STATE"
        datos = _json_en_mensaje(mensaje)

        hora = datos.get("Time")
        assert isinstance(hora, str), "falta Time"
        try:
            datetime.fromisoformat(hora.replace("Z", "+00:00"))
        except ValueError:
            pytest.fail(f"Time no está en formato ISO 8601: {hora!r}")

        uptime = datos.get("Uptime")
        assert isinstance(uptime, str), "falta Uptime"
        assert re.fullmatch(r"\d+T\d{2}:\d{2}:\d{2}", uptime), (
            f"formato Uptime incorrecto: {uptime!r}"
        )

        uptime_sec = datos.get("UptimeSec")
        assert isinstance(uptime_sec, int), "UptimeSec debe ser entero"

        dias, reloj = uptime.split("T")
        horas, minutos, segundos = map(int, reloj.split(":"))
        calculado = (
            int(dias) * 86400 + horas * 3600 + minutos * 60 + segundos
        )
        assert uptime_sec == calculado, "Uptime y UptimeSec no coinciden"
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-012")
def test_lwt_online_se_entrega_retenido():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_LWT)
        online = captura.esperar(
            lambda m: m[0] == TOPIC_LWT and m[1] == "Online",
            timeout=3.0,
        )
        assert online is not None, "no se recibió Online en LWT"
        assert online[2] is True, "Online no se entregó como mensaje retenido"
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-013")
def test_lwt_publica_offline_ante_desconexion_abrupta():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_LWT)
        # Descarta el Online retenido recibido al suscribirse.
        desde = captura.longitud()

        publicar(cliente, "sim/enchufe/control", "desconectar")
        offline = captura.esperar(
            lambda m: m[0] == TOPIC_LWT and m[1] == "Offline",
            timeout=5.0,
            desde=desde,
        )
        assert offline is not None, "no se recibió Offline tras la desconexión abrupta"
        assert offline[2] is True, "Offline no quedó retenido"

        online = captura.esperar(
            lambda m: m[0] == TOPIC_LWT and m[1] == "Online",
            timeout=6.0,
            desde=desde,
        )
        assert online is not None, "el enchufe no volvió a publicar Online"
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-014")
def test_power_no_se_entrega_como_mensaje_retenido():
    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_POWER)
        time.sleep(0.5)
        retenidos = captura.coincidentes(
            lambda m: m[0] == TOPIC_POWER and m[2] is True
        )
        assert retenidos == [], (
            f"se recibió POWER retenido: {[m[1] for m in retenidos]}"
        )
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-018")
def test_otro_cliente_no_puede_publicar_en_temas_de_estado_o_telemetria():
    cliente, captura = conectar()
    sufijo = uuid.uuid4().hex
    temas = (
        f"stat/enchufe/__acl_probe/{sufijo}",
        f"tele/enchufe/__acl_probe/{sufijo}",
    )
    try:
        for tema in temas:
            captura.suscribir_y_esperar(cliente, tema)

        desde = captura.longitud()
        for tema in temas:
            publicar(cliente, tema, "ACL_PROBE", qos=1)

        time.sleep(0.8)
        recibidos = captura.coincidentes(
            lambda m: m[0] in temas and m[1] == "ACL_PROBE",
            desde=desde,
        )
        assert recibidos == [], (
            "el usuario de pruebas pudo publicar en temas protegidos"
        )
    finally:
        desconectar(cliente)


@pytest.mark.verifica("REQ-020")
def test_solo_cliente_autenticado_puede_cambiar_configuracion():
    # Sin credenciales, el cliente no puede establecer una sesión para cambiar
    # TelePeriod. El cliente autenticado sí debe poder hacerlo.
    _publicar_sin_credenciales_y_comprobar_rechazo()

    cliente, captura = conectar()
    try:
        captura.suscribir_y_esperar(cliente, TOPIC_RESULT)
        resultado = _establecer_periodo(cliente, captura, 30)
        assert resultado is not None, (
            "el cliente autenticado no pudo cambiar TelePeriod"
        )
    finally:
        try:
            _establecer_periodo(cliente, captura, 10, timeout=2.0)
        finally:
            desconectar(cliente)
