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


class Sesion:
    def __init__(self, usuario="pruebas", contrasena=CONTRASENA):
        self.mensajes = queue.Queue()
        self.conectado = threading.Event()
        self.subscrito = threading.Event()
        self.razon_conexion = None

        self.cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        if usuario is not None:
            self.cliente.username_pw_set(usuario, contrasena)

        self.cliente.on_connect = self._al_conectar
        self.cliente.on_subscribe = self._al_subscribir
        self.cliente.on_message = self._al_recibir

        self.cliente.connect(HOST, PUERTO, keepalive=30)
        self.cliente.loop_start()
        if not self.conectado.wait(4):
            self.cerrar()
            raise AssertionError("no se recibió CONNACK en 4 s")
        if self.razon_conexion != 0:
            razon = self.razon_conexion
            self.cerrar()
            raise AssertionError(f"conexión MQTT rechazada: {razon}")

    def _al_conectar(self, _cliente, _usuario, _flags, razon, _propiedades):
        self.razon_conexion = int(razon)
        self.conectado.set()

    def _al_subscribir(self, _cliente, _usuario, _mid, _razones, _propiedades):
        self.subscrito.set()

    def _al_recibir(self, _cliente, _usuario, mensaje):
        self.mensajes.put(
            (
                mensaje.topic,
                mensaje.payload.decode("utf-8"),
                mensaje.retain,
                time.monotonic(),
            )
        )

    def subscribir(self, *temas):
        resultado = self.cliente.subscribe([(tema, 1) for tema in temas])
        if resultado[0] != mqtt.MQTT_ERR_SUCCESS:
            raise AssertionError(f"no se pudo subscribir a {temas}")
        if not self.subscrito.wait(4):
            raise AssertionError(f"no llegó SUBACK para {temas}")

    def esperar(self, tema, timeout=3.0):
        limite = time.monotonic() + timeout
        while True:
            restante = limite - time.monotonic()
            if restante <= 0:
                raise AssertionError(f"no llegó un mensaje en {tema} en {timeout} s")
            try:
                mensaje = self.mensajes.get(timeout=restante)
            except queue.Empty as exc:
                raise AssertionError(
                    f"no llegó un mensaje en {tema} en {timeout} s"
                ) from exc
            if mensaje[0] == tema:
                return mensaje

    def cerrar(self):
        try:
            self.cliente.disconnect()
        finally:
            self.cliente.loop_stop()


def publicar(cliente, tema, carga):
    resultado = cliente.publish(tema, carga, qos=1)
    if resultado.rc != mqtt.MQTT_ERR_SUCCESS:
        raise AssertionError(f"falló la publicación en {tema}")


def enviar_potencia(sesion, carga):
    publicar(sesion.cliente, "cmnd/enchufe/POWER", carga)


def configurar_periodo(sesion, periodo):
    publicar(
        sesion.cliente,
        "cmnd/enchufe/TelePeriod",
        str(periodo),
    )
    mensaje = sesion.esperar("stat/enchufe/RESULT", timeout=4)
    resultado = json.loads(mensaje[1])
    assert resultado.get("TelePeriod") == periodo


def conexion_anonima_rechazada():
    conectado = threading.Event()
    razones = []
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    def al_conectar(_cliente, _usuario, _flags, razon, _propiedades):
        razones.append(int(razon))
        conectado.set()

    cliente.on_connect = al_conectar
    try:
        cliente.connect(HOST, PUERTO, keepalive=10)
        cliente.loop_start()
        conectado.wait(3)
        return not razones or razones[0] != 0
    except (OSError, ValueError):
        return True
    finally:
        try:
            cliente.disconnect()
        except Exception:
            pass
        cliente.loop_stop()


@pytest.mark.verifica("REQ-001")
def test_on_se_confirma_en_menos_de_un_segundo():
    sesion = Sesion()
    try:
        sesion.subscribir("stat/enchufe/POWER")
        inicio = time.monotonic()
        enviar_potencia(sesion, "ON")
        _, estado, _, recibido_en = sesion.esperar(
            "stat/enchufe/POWER", timeout=1.0
        )
        assert estado == "ON"
        assert recibido_en - inicio < 1.0
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-002")
def test_telemetria_respeta_teleperiod_e_incluye_power():
    sesion = Sesion()
    try:
        sesion.subscribir(
            "stat/enchufe/RESULT",
            "tele/enchufe/STATE",
        )
        configurar_periodo(sesion, 10)
        primera = sesion.esperar("tele/enchufe/STATE", timeout=14)
        segunda = sesion.esperar("tele/enchufe/STATE", timeout=14)

        delta = segunda[3] - primera[3]
        assert 7 <= delta <= 14, f"intervalo de telemetría inesperado: {delta:.2f} s"
        estado = json.loads(segunda[1])
        assert estado["POWER"] in ("ON", "OFF")
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-003")
def test_el_broker_rechaza_conexiones_sin_autenticacion():
    assert conexion_anonima_rechazada(), "el bróker aceptó una conexión anónima"


@pytest.mark.verifica("REQ-005")
def test_off_apaga_y_confirma_el_estado():
    sesion = Sesion()
    try:
        sesion.subscribir("stat/enchufe/POWER")
        enviar_potencia(sesion, "OFF")
        _, estado, _, _ = sesion.esperar("stat/enchufe/POWER")
        assert estado == "OFF"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-006")
def test_toggle_cambia_al_estado_contrario():
    sesion = Sesion()
    try:
        sesion.subscribir("stat/enchufe/POWER")
        enviar_potencia(sesion, "OFF")
        assert sesion.esperar("stat/enchufe/POWER")[1] == "OFF"

        enviar_potencia(sesion, "TOGGLE")
        assert sesion.esperar("stat/enchufe/POWER")[1] == "ON"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-007")
def test_cargas_1_y_0_equivalen_a_on_y_off():
    sesion = Sesion()
    try:
        sesion.subscribir("stat/enchufe/POWER")

        enviar_potencia(sesion, "1")
        assert sesion.esperar("stat/enchufe/POWER")[1] == "ON"

        enviar_potencia(sesion, "0")
        assert sesion.esperar("stat/enchufe/POWER")[1] == "OFF"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-008")
def test_cada_orden_de_potencia_publica_result_con_power():
    sesion = Sesion()
    try:
        sesion.subscribir("stat/enchufe/RESULT")

        for carga, esperado in (("ON", "ON"), ("OFF", "OFF")):
            enviar_potencia(sesion, carga)
            resultado = json.loads(
                sesion.esperar("stat/enchufe/RESULT")[1]
            )
            assert resultado.get("POWER") == esperado
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-009")
def test_carga_vacia_consulta_el_estado_sin_cambiarlo():
    sesion = Sesion()
    try:
        sesion.subscribir("stat/enchufe/POWER")
        enviar_potencia(sesion, "ON")
        assert sesion.esperar("stat/enchufe/POWER")[1] == "ON"

        enviar_potencia(sesion, "")
        assert sesion.esperar("stat/enchufe/POWER")[1] == "ON"
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-010")
def test_teleperiod_se_adopta_y_se_confirma():
    sesion = Sesion()
    try:
        sesion.subscribir("stat/enchufe/RESULT")
        publicar(sesion.cliente, "cmnd/enchufe/TelePeriod", "30")
        resultado = json.loads(
            sesion.esperar("stat/enchufe/RESULT")[1]
        )
        assert resultado.get("TelePeriod") == 30
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-011")
def test_telemetria_incluye_hora_y_tiempos_de_actividad():
    sesion = Sesion()
    try:
        sesion.subscribir(
            "stat/enchufe/RESULT",
            "tele/enchufe/STATE",
        )
        configurar_periodo(sesion, 10)
        estado = json.loads(
            sesion.esperar("tele/enchufe/STATE", timeout=14)[1]
        )

        datetime.fromisoformat(estado["Time"].replace("Z", "+00:00"))
        uptime = estado["Uptime"]
        coincidencia = re.fullmatch(r"(\d+)T(\d{2}):(\d{2}):(\d{2})", uptime)
        assert coincidencia, f"formato Uptime inesperado: {uptime!r}"

        dias, horas, minutos, segundos = map(int, coincidencia.groups())
        total = dias * 86400 + horas * 3600 + minutos * 60 + segundos
        assert isinstance(estado["UptimeSec"], int)
        assert estado["UptimeSec"] == total
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-012")
def test_online_se_publica_retenido_en_lwt():
    sesion = Sesion()
    try:
        sesion.subscribir("tele/enchufe/LWT")
        _, carga, retenido, _ = sesion.esperar("tele/enchufe/LWT", timeout=4)
        assert carga == "Online"
        assert retenido is True
    finally:
        sesion.cerrar()


@pytest.mark.verifica("REQ-013")
def test_desconexion_no_ordenada_publica_offline_en_lwt():
    monitor = Sesion()
    control = Sesion()
    try:
        monitor.subscribir("tele/enchufe/LWT")
        control.subscribir("sim/enchufe/control")

        publicar(control.cliente, "sim/enchufe/control", "desconectar")
        _, carga, _, _ = monitor.esperar("tele/enchufe/LWT", timeout=5)
        assert carga == "Offline"
    finally:
        control.cerrar()
        monitor.cerrar()


@pytest.mark.verifica("REQ-014")
def test_power_no_se_entrega_como_mensaje_retenido():
    emisor = Sesion()
    suscriptor = Sesion()
    try:
        emisor.subscribir("stat/enchufe/POWER")
        enviar_potencia(emisor, "ON")
        assert emisor.esperar("stat/enchufe/POWER")[1] == "ON"

        suscriptor.subscribir("stat/enchufe/POWER")
        limite = time.monotonic() + 1.0
        while time.monotonic() < limite:
            try:
                tema, _carga, retenido, _momento = suscriptor.mensajes.get(
                    timeout=limite - time.monotonic()
                )
            except queue.Empty:
                break
            if tema == "stat/enchufe/POWER" and retenido:
                pytest.fail("stat/enchufe/POWER se entregó como retenido")
    finally:
        suscriptor.cerrar()
        emisor.cerrar()


@pytest.mark.verifica("REQ-018")
def test_cliente_de_pruebas_no_puede_publicar_en_temas_de_estado_o_telemetria():
    monitor = Sesion()
    try:
        monitor.subscribir(
            "stat/enchufe/POWER",
            "tele/enchufe/STATE",
        )

        for tema in ("stat/enchufe/POWER", "tele/enchufe/STATE"):
            emisor = Sesion()
            marcador = "ACL_PROBE_NO_AUTORIZADO"
            try:
                publicar(emisor.cliente, tema, marcador)
                limite = time.monotonic() + 1.0
                while time.monotonic() < limite:
                    try:
                        tema_recibido, carga, _, _ = monitor.mensajes.get(
                            timeout=limite - time.monotonic()
                        )
                    except queue.Empty:
                        break
                    assert not (
                        tema_recibido == tema and carga == marcador
                    ), f"el bróker permitió publicar en {tema}"
            finally:
                emisor.cerrar()
    finally:
        monitor.cerrar()


@pytest.mark.verifica("REQ-020")
def test_un_cliente_sin_autenticar_no_puede_cambiar_configuracion():
    assert conexion_anonima_rechazada(), (
        "un cliente sin autenticar pudo conectarse y podría publicar "
        "cambios de configuración"
    )
