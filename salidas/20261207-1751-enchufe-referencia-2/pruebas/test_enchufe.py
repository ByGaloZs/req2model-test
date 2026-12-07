import datetime as dt
import json
import os
import queue
import re
import threading
import time
import uuid

import paho.mqtt.client as mqtt
import pytest


HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get(
    "MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local"
)


class SondaMQTT:
    def __init__(self):
        self.cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.cliente.username_pw_set("pruebas", CONTRASENA)
        self.mensajes = {}
        self._condicion = threading.Condition()
        self._suscripciones_confirmadas = set()

        self.cliente.on_message = self._al_recibir
        self.cliente.on_subscribe = self._al_suscribir
        self.cliente.connect(HOST, PUERTO)
        self.cliente.loop_start()

    def _al_recibir(self, _cliente, _userdata, mensaje):
        cola = self.mensajes.setdefault(mensaje.topic, queue.Queue())
        cola.put(
            (
                mensaje.payload.decode("utf-8"),
                mensaje.retain,
                time.monotonic(),
            )
        )

    def _al_suscribir(self, _cliente, _userdata, mid, _reason_codes, _props):
        with self._condicion:
            self._suscripciones_confirmadas.add(mid)
            self._condicion.notify_all()

    def suscribir(self, *temas):
        for tema in temas:
            self.mensajes.setdefault(tema, queue.Queue())
            resultado, mid = self.cliente.subscribe(tema)
            assert resultado == mqtt.MQTT_ERR_SUCCESS
            limite = time.monotonic() + 3
            with self._condicion:
                while mid not in self._suscripciones_confirmadas:
                    restante = limite - time.monotonic()
                    assert restante > 0, f"no se confirmó la suscripción a {tema}"
                    self._condicion.wait(restante)

    def publicar(self, tema, carga):
        info = self.cliente.publish(tema, carga)
        assert info.rc == mqtt.MQTT_ERR_SUCCESS
        info.wait_for_publish(timeout=3)

    def recibir(self, tema, timeout=3):
        try:
            return self.mensajes[tema].get(timeout=timeout)
        except queue.Empty:
            pytest.fail(f"no llegó ningún mensaje en {tema} en {timeout} s")

    def vaciar(self, tema):
        cola = self.mensajes[tema]
        while True:
            try:
                cola.get_nowait()
            except queue.Empty:
                return

    def cerrar(self):
        self.cliente.disconnect()
        self.cliente.loop_stop()


def nueva_sonda(*temas):
    sonda = SondaMQTT()
    sonda.suscribir(*temas)
    return sonda


@pytest.mark.verifica("REQ-001")
def test_on_confirma_estado_en_menos_de_un_segundo():
    sonda = nueva_sonda("stat/enchufe/POWER")
    try:
        inicio = time.monotonic()
        sonda.publicar("cmnd/enchufe/POWER", "ON")
        carga, _, recibido = sonda.recibir("stat/enchufe/POWER", timeout=1)
        assert carga == "ON"
        assert recibido - inicio < 1
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-002")
def test_telemetria_periodica_incluye_power():
    sonda = nueva_sonda("stat/enchufe/RESULT", "tele/enchufe/STATE")
    try:
        sonda.publicar("cmnd/enchufe/TelePeriod", "10")
        resultado, _, _ = sonda.recibir("stat/enchufe/RESULT")
        assert json.loads(resultado)["TelePeriod"] == 10

        primera, _, t1 = sonda.recibir("tele/enchufe/STATE", timeout=15)
        segunda, _, t2 = sonda.recibir("tele/enchufe/STATE", timeout=15)
        for carga in (primera, segunda):
            assert json.loads(carga)["POWER"] in ("ON", "OFF")
        assert 8 <= t2 - t1 <= 14
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-003")
def test_el_broker_rechaza_conexion_sin_credenciales():
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    conectado = threading.Event()
    aceptado = []

    def al_conectar(_cliente, _userdata, _flags, razon, _props):
        aceptado.append(not razon.is_failure)
        conectado.set()

    cliente.on_connect = al_conectar

    try:
        cliente.connect(HOST, PUERTO)
        cliente.loop_start()
        assert conectado.wait(3), "el bróker no respondió a la conexión anónima"
        assert aceptado == [False], "el bróker aceptó una conexión sin credenciales"
    except (OSError, mqtt.MQTTException):
        # Un rechazo a nivel de conexión también satisface el requisito.
        pass
    finally:
        try:
            cliente.disconnect()
        except (OSError, mqtt.MQTTException):
            pass
        cliente.loop_stop()


@pytest.mark.verifica("REQ-005")
def test_off_apaga_y_confirma():
    sonda = nueva_sonda("stat/enchufe/POWER")
    try:
        sonda.publicar("cmnd/enchufe/POWER", "OFF")
        carga, _, _ = sonda.recibir("stat/enchufe/POWER")
        assert carga == "OFF"
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-006")
def test_toggle_invierte_y_confirma_el_estado():
    sonda = nueva_sonda("stat/enchufe/POWER")
    try:
        sonda.publicar("cmnd/enchufe/POWER", "")
        estado, _, _ = sonda.recibir("stat/enchufe/POWER")
        assert estado in ("ON", "OFF")

        esperado = "OFF" if estado == "ON" else "ON"
        sonda.publicar("cmnd/enchufe/POWER", "TOGGLE")
        nuevo, _, _ = sonda.recibir("stat/enchufe/POWER")
        assert nuevo == esperado
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-007")
def test_1_y_0_son_equivalentes_a_on_y_off():
    sonda = nueva_sonda("stat/enchufe/POWER")
    try:
        sonda.publicar("cmnd/enchufe/POWER", "1")
        estado, _, _ = sonda.recibir("stat/enchufe/POWER")
        assert estado == "ON"

        sonda.publicar("cmnd/enchufe/POWER", "0")
        estado, _, _ = sonda.recibir("stat/enchufe/POWER")
        assert estado == "OFF"
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-008")
def test_orden_de_potencia_publica_resultado_json():
    sonda = nueva_sonda("stat/enchufe/RESULT")
    try:
        sonda.publicar("cmnd/enchufe/POWER", "ON")
        carga, _, _ = sonda.recibir("stat/enchufe/RESULT")
        assert json.loads(carga)["POWER"] == "ON"
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-009")
def test_carga_vacia_consulta_el_estado_actual():
    sonda = nueva_sonda("stat/enchufe/POWER")
    try:
        sonda.publicar("cmnd/enchufe/POWER", "")
        estado, _, _ = sonda.recibir("stat/enchufe/POWER")
        assert estado in ("ON", "OFF")
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-010")
def test_teleperiod_valido_se_adopta_y_se_confirma():
    sonda = nueva_sonda("stat/enchufe/RESULT")
    try:
        sonda.publicar("cmnd/enchufe/TelePeriod", "30")
        carga, _, _ = sonda.recibir("stat/enchufe/RESULT")
        assert json.loads(carga)["TelePeriod"] == 30
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-011")
def test_telemetria_incluye_hora_y_uptime_coherentes():
    sonda = nueva_sonda("stat/enchufe/RESULT", "tele/enchufe/STATE")
    try:
        sonda.publicar("cmnd/enchufe/TelePeriod", "10")
        sonda.recibir("stat/enchufe/RESULT")

        carga, _, _ = sonda.recibir("tele/enchufe/STATE", timeout=15)
        estado = json.loads(carga)

        hora = estado["Time"]
        dt.datetime.fromisoformat(hora.replace("Z", "+00:00"))

        uptime_sec = estado["UptimeSec"]
        assert isinstance(uptime_sec, int) and uptime_sec >= 0
        assert estado["POWER"] in ("ON", "OFF")

        coincidencia = re.fullmatch(
            r"(\d+)T(\d{2}):(\d{2}):(\d{2})", estado["Uptime"]
        )
        assert coincidencia, "Uptime no tiene el formato <días>T<hh>:<mm>:<ss>"
        dias, horas, minutos, segundos = map(int, coincidencia.groups())
        calculado = dias * 86400 + horas * 3600 + minutos * 60 + segundos
        assert calculado == uptime_sec
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-012")
def test_lwt_online_se_publica_retenido():
    sonda = nueva_sonda("tele/enchufe/LWT")
    try:
        carga, retenido, _ = sonda.recibir("tele/enchufe/LWT", timeout=3)
        assert carga == "Online"
        assert retenido is True
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-013")
def test_lwt_publica_offline_ante_perdida_inesperada():
    sonda = nueva_sonda("tele/enchufe/LWT")
    try:
        # Descarta el Online retenido recibido al suscribirse.
        sonda.vaciar("tele/enchufe/LWT")
        sonda.publicar("sim/enchufe/control", "desconectar")

        mensajes = []
        limite = time.monotonic() + 8
        while time.monotonic() < limite:
            restante = limite - time.monotonic()
            carga, _, _ = sonda.recibir("tele/enchufe/LWT", timeout=restante)
            mensajes.append(carga)
            if carga == "Offline":
                break

        assert "Offline" in mensajes
        assert sonda.recibir("tele/enchufe/LWT", timeout=6)[0] == "Online"
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-014")
def test_power_no_se_entrega_como_mensaje_retenido():
    sonda = nueva_sonda("stat/enchufe/POWER")
    try:
        # La suscripción solo debe recibir mensajes retenidos almacenados previamente.
        with pytest.raises(queue.Empty):
            sonda.mensajes["stat/enchufe/POWER"].get(timeout=0.7)
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-018")
def test_usuario_de_pruebas_no_puede_publicar_en_temas_de_estado_o_telemetria():
    sonda = nueva_sonda()
    try:
        marcador = f"ACL_PROBE_{uuid.uuid4().hex}"
        temas = (
            f"stat/enchufe/__acl_probe_{uuid.uuid4().hex}",
            f"tele/enchufe/__acl_probe_{uuid.uuid4().hex}",
        )
        sonda.suscribir(*temas)

        for tema in temas:
            sonda.publicar(tema, marcador)
            try:
                carga, _, _ = sonda.mensajes[tema].get(timeout=1)
            except queue.Empty:
                continue
            assert carga != marcador, f"se aceptó una publicación no autorizada en {tema}"
    finally:
        sonda.cerrar()
