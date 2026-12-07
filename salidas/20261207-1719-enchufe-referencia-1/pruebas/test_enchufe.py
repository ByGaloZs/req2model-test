import json
import os
import queue
import re
import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt
import pytest


HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get(
    "MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local"
)


class SesionMQTT:
    def __init__(self, usuario="pruebas", contrasena=CONTRASENA):
        self.mensajes = queue.Queue()
        self.guardados = []
        self.suback = threading.Event()
        self.cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            protocol=mqtt.MQTTv311,
        )
        self.cliente.username_pw_set(usuario, contrasena)
        self.cliente.on_message = self._al_recibir
        self.cliente.on_subscribe = self._al_subscribir
        self.cliente.connect(HOST, PUERTO, keepalive=30)
        self.cliente.loop_start()

    def _al_recibir(self, _cliente, _userdata, mensaje):
        self.mensajes.put(
            (mensaje.topic, mensaje.payload.decode("utf-8"), mensaje.retain)
        )

    def _al_subscribir(self, _cliente, _userdata, _mid, _reason_codes, _props):
        self.suback.set()

    def subscribe(self, tema):
        self.suback.clear()
        resultado, _mid = self.cliente.subscribe(tema, qos=0)
        assert resultado == mqtt.MQTT_ERR_SUCCESS
        assert self.suback.wait(2), f"no se confirmó la suscripción a {tema}"

    def publish(self, tema, carga):
        info = self.cliente.publish(tema, carga, qos=0, retain=False)
        assert info.rc == mqtt.MQTT_ERR_SUCCESS
        info.wait_for_publish(timeout=2)

    def recibir(self, tema, timeout=3):
        for i, elemento in enumerate(self.guardados):
            if elemento[0] == tema:
                return self.guardados.pop(i)

        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            try:
                elemento = self.mensajes.get(timeout=max(0.01, limite - time.monotonic()))
            except queue.Empty:
                break
            if elemento[0] == tema:
                return elemento
            self.guardados.append(elemento)

        raise AssertionError(f"no llegó ningún mensaje en {tema} en {timeout} s")

    def cerrar(self):
        self.cliente.loop_stop()
        self.cliente.disconnect()


def nueva_sesion():
    return SesionMQTT()


@pytest.mark.verifica("REQ-001")
def test_on_confirma_estado_en_menos_de_un_segundo():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/POWER")
        inicio = time.monotonic()
        sesion.publish("cmnd/enchufe/POWER", "ON")
        _tema, carga, _retenido = sesion.recibir(
            "stat/enchufe/POWER", timeout=1.0
        )
        assert carga == "ON"
        assert time.monotonic() - inicio < 1.0
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-002")
def test_telemetria_usa_teleperiod_e_incluye_power():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("tele/enchufe/STATE")
        sesion.subscribe("stat/enchufe/RESULT")
        sesion.publish("cmnd/enchufe/TelePeriod", "10")
        sesion.recibir("stat/enchufe/RESULT", timeout=3)

        primero = sesion.recibir("tele/enchufe/STATE", timeout=15)
        t1 = time.monotonic()
        segundo = sesion.recibir("tele/enchufe/STATE", timeout=15)
        t2 = time.monotonic()

        for _tema, carga, _retenido in (primero, segundo):
            estado = json.loads(carga)
            assert estado["POWER"] in ("ON", "OFF")

        intervalo = t2 - t1
        assert 7 <= intervalo <= 13, f"intervalo de telemetría inesperado: {intervalo:.1f}s"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-003")
def test_el_broker_rechaza_conexiones_sin_credenciales():
    # Confirma primero que el endpoint MQTT es accesible con credenciales válidas.
    sesion = nueva_sesion()
    sesion.cerrar()

    conectado = threading.Event()
    desconectado = threading.Event()
    resultado_connack = []

    anonimo = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        protocol=mqtt.MQTTv311,
    )

    def al_conectar(_cliente, _userdata, _flags, razon, _props):
        resultado_connack.append(razon)
        conectado.set()

    def al_desconectar(
        _cliente, _userdata, _flags, _razon, _props
    ):
        desconectado.set()

    anonimo.on_connect = al_conectar
    anonimo.on_disconnect = al_desconectar

    try:
        anonimo.connect(HOST, PUERTO, keepalive=10)
        anonimo.loop_start()
        hubo_connack = conectado.wait(3)
        if hubo_connack:
            assert resultado_connack[0] != 0, "el bróker aceptó una conexión anónima"
        else:
            assert desconectado.wait(1), "no se observó rechazo de la conexión anónima"
    finally:
        anonimo.loop_stop()
        try:
            anonimo.disconnect()
        except Exception:
            pass


@pytest.mark.verifica("REQ-005")
def test_off_apaga_y_confirma_el_estado():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/POWER")
        sesion.publish("cmnd/enchufe/POWER", "OFF")
        _tema, carga, _retenido = sesion.recibir("stat/enchufe/POWER")
        assert carga == "OFF"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-006")
def test_toggle_cambia_al_estado_contrario():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/POWER")
        sesion.publish("cmnd/enchufe/POWER", "OFF")
        assert sesion.recibir("stat/enchufe/POWER")[1] == "OFF"

        sesion.publish("cmnd/enchufe/POWER", "TOGGLE")
        assert sesion.recibir("stat/enchufe/POWER")[1] == "ON"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-007")
@pytest.mark.parametrize(
    ("carga", "esperado"),
    [("1", "ON"), ("0", "OFF")],
)
def test_cargas_numericas_equivalen_a_on_y_off(carga, esperado):
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/POWER")
        sesion.publish("cmnd/enchufe/POWER", carga)
        assert sesion.recibir("stat/enchufe/POWER")[1] == esperado
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-008")
def test_orden_de_potencia_publica_result_json():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/RESULT")
        sesion.publish("cmnd/enchufe/POWER", "ON")
        _tema, carga, _retenido = sesion.recibir("stat/enchufe/RESULT")
        assert json.loads(carga)["POWER"] == "ON"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-009")
def test_carga_vacia_consulta_estado_sin_cambiarlo():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/POWER")
        sesion.publish("cmnd/enchufe/POWER", "OFF")
        assert sesion.recibir("stat/enchufe/POWER")[1] == "OFF"

        sesion.publish("cmnd/enchufe/POWER", b"")
        assert sesion.recibir("stat/enchufe/POWER")[1] == "OFF"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-010")
def test_teleperiod_valido_se_confirma_en_result():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/RESULT")
        sesion.publish("cmnd/enchufe/TelePeriod", "30")
        _tema, carga, _retenido = sesion.recibir("stat/enchufe/RESULT")
        assert json.loads(carga)["TelePeriod"] == 30
    finally:
        # Restaura el valor rápido de pruebas, incluso si falla la aserción.
        try:
            sesion.publish("cmnd/enchufe/TelePeriod", "10")
        finally:
            sesion.cerrar()


@pytest.mark.verifica("REQ-011")
def test_telemetria_incluye_hora_y_uptime_coherentes():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("tele/enchufe/STATE")
        _tema, carga, _retenido = sesion.recibir(
            "tele/enchufe/STATE", timeout=15
        )
        estado = json.loads(carga)

        datetime.fromisoformat(estado["Time"].replace("Z", "+00:00"))
        uptime_sec = estado["UptimeSec"]
        assert isinstance(uptime_sec, int)

        coincidencia = re.fullmatch(
            r"(\d+)T(\d{2}):(\d{2}):(\d{2})", estado["Uptime"]
        )
        assert coincidencia, f"formato Uptime inesperado: {estado['Uptime']}"
        dias, horas, minutos, segundos = map(int, coincidencia.groups())
        calculado = dias * 86400 + horas * 3600 + minutos * 60 + segundos
        assert calculado == uptime_sec
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-012")
def test_lwt_online_se_entrega_retenido():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("tele/enchufe/LWT")
        _tema, carga, retenido = sesion.recibir(
            "tele/enchufe/LWT", timeout=3
        )
        assert carga == "Online"
        assert retenido, "Online no se recibió como mensaje retenido"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-013")
def test_lwt_publica_offline_ante_desconexion_inesperada():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("tele/enchufe/LWT")
        sesion.publish("sim/enchufe/control", "desconectar")
        _tema, carga, _retenido = sesion.recibir(
            "tele/enchufe/LWT", timeout=5
        )
        assert carga == "Offline"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-014")
def test_estado_power_no_se_entrega_retenido():
    sesion = nueva_sesion()
    try:
        sesion.subscribe("stat/enchufe/POWER")
        sesion.publish("cmnd/enchufe/POWER", "ON")
        assert sesion.recibir("stat/enchufe/POWER")[1] == "ON"
    finally:
        sesion.cerrar()

    suscriptor_nuevo = nueva_sesion()
    try:
        suscriptor_nuevo.subscribe("stat/enchufe/POWER")
        with pytest.raises(AssertionError, match="no llegó ningún mensaje"):
            suscriptor_nuevo.recibir("stat/enchufe/POWER", timeout=1.0)
    finally:
        suscriptor_nuevo.cerrar()


@pytest.mark.verifica("REQ-018")
def test_usuario_de_pruebas_no_puede_publicar_en_temas_de_estado():
    sesion = nueva_sesion()
    tema_prueba = "stat/enchufe/prueba_acl_unica"
    try:
        sesion.subscribe(tema_prueba)
        sesion.publish(tema_prueba, "PUBLICACION_NO_AUTORIZADA")
        with pytest.raises(AssertionError, match="no llegó ningún mensaje"):
            sesion.recibir(tema_prueba, timeout=1.0)
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-020")
def test_sin_autenticacion_no_se_puede_conectar_para_cambiar_configuracion():
    # El rechazo de una conexión anónima impide que esa sesión publique
    # cambios de configuración. No se envía una orden anónima de prueba,
    # para evitar alterar la configuración del dispositivo.
    conectado = threading.Event()
    desconectado = threading.Event()
    resultado_connack = []

    anonimo = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        protocol=mqtt.MQTTv311,
    )

    def al_conectar(_cliente, _userdata, _flags, razon, _props):
        resultado_connack.append(razon)
        conectado.set()

    def al_desconectar(
        _cliente, _userdata, _flags, _razon, _props
    ):
        desconectado.set()

    anonimo.on_connect = al_conectar
    anonimo.on_disconnect = al_desconectar

    try:
        anonimo.connect(HOST, PUERTO, keepalive=10)
        anonimo.loop_start()
        hubo_connack = conectado.wait(3)
        if hubo_connack:
            assert resultado_connack[0] != 0, (
                "el bróker aceptó una sesión sin autenticar"
            )
        else:
            assert desconectado.wait(1), (
                "no se observó rechazo de la conexión sin autenticar"
            )
    finally:
        anonimo.loop_stop()
        try:
            anonimo.disconnect()
        except Exception:
            pass
