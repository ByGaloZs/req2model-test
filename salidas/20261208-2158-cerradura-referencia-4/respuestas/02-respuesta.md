REQ-011 no se puede verificar de forma concluyente mediante una prueba MQTT segura y acotada: requiere evaluar los controles contra fuerza bruta sin realizar intentos masivos. Por eso no incluyo una prueba para ese requisito.

```sysml
package CerraduraIoT {
    part def CerrojoMotorizado {
        attribute tiempoMovimiento : Real;
    }

    part def ClienteMQTT {
        attribute temaOrdenes : String;
        attribute temaEstado : String;
        attribute temaDisponibilidad : String;
    }

    part def BrokerMQTT {
        attribute requiereAutenticacion : Boolean;
        attribute aplicaACL : Boolean;
    }

    part def Cerradura {
        part cerrojo : CerrojoMotorizado;
        part clienteMQTT : ClienteMQTT;
    }

    part def SistemaCerradura {
        part cerradura : Cerradura;
        part broker : BrokerMQTT;
    }

    requirement def 'REQ-001' {
        doc /* LOCK con código correcto produce LOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def 'REQ-002' {
        doc /* UNLOCK con código correcto produce UNLOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def 'REQ-003' {
        doc /* Durante el movimiento se publica LOCKING o UNLOCKING antes del estado final. */
    }
    requirement def 'REQ-004' {
        doc /* El estado en cerradura/state se publica retenido. */
    }
    requirement def 'REQ-005' {
        doc /* Al conectarse, la cerradura publica online retenido en cerradura/availability. */
    }
    requirement def 'REQ-006' {
        doc /* Una desconexión inesperada provoca la publicación de offline en availability. */
    }
    requirement def 'REQ-007' {
        doc /* Las acciones distintas de LOCK y UNLOCK se ignoran sin publicar ni cambiar estado. */
    }
    requirement def 'REQ-008' {
        doc /* Las órdenes sin código o con código incorrecto se ignoran sin publicar ni cambiar estado. */
    }
    requirement def 'REQ-009' {
        doc /* El bróker rechaza conexiones MQTT sin autenticación. */
    }
    requirement def 'REQ-010' {
        doc /* Solo la cerradura puede publicar en cerradura/state y cerradura/availability. */
    }
    requirement def 'REQ-011' {
        doc /* Los ataques de fuerza bruta contra el código deben ser impracticables. */
    }

    verification def 'Verificar REQ-001' {
        subject sut : SistemaCerradura;
        verify 'REQ-001';
        doc /* Prueba MQTT: medir desde la publicación de LOCK hasta LOCKED. */
    }
    verification def 'Verificar REQ-002' {
        subject sut : SistemaCerradura;
        verify 'REQ-002';
        doc /* Prueba MQTT: medir desde la publicación de UNLOCK hasta UNLOCKED. */
    }
    verification def 'Verificar REQ-003' {
        subject sut : SistemaCerradura;
        verify 'REQ-003';
        doc /* Prueba MQTT: comprobar el orden de los estados intermedio y final. */
    }
    verification def 'Verificar REQ-004' {
        subject sut : SistemaCerradura;
        verify 'REQ-004';
        doc /* Suscribirse después y comprobar que el estado recibido es retenido. */
    }
    verification def 'Verificar REQ-005' {
        subject sut : SistemaCerradura;
        verify 'REQ-005';
        doc /* Suscribirse después y comprobar que online se recibe retenido. */
    }
    verification def 'Verificar REQ-006' {
        subject sut : SistemaCerradura;
        verify 'REQ-006';
        doc /* Activar el control del banco de pruebas y observar el mensaje LWT offline. */
    }
    verification def 'Verificar REQ-007' {
        subject sut : SistemaCerradura;
        verify 'REQ-007';
        doc /* Publicar una acción desconocida y comprobar que no hay publicaciones de salida. */
    }
    verification def 'Verificar REQ-008' {
        subject sut : SistemaCerradura;
        verify 'REQ-008';
        doc /* Publicar órdenes sin código y con código incorrecto; comprobar que no hay salidas. */
    }
    verification def 'Verificar REQ-009' {
        subject sut : BrokerMQTT;
        verify 'REQ-009';
        doc /* Intentar establecer una sesión MQTT sin credenciales y comprobar el rechazo. */
    }
    verification def 'Verificar REQ-010' {
        subject sut : BrokerMQTT;
        verify 'REQ-010';
        doc /* Intentar publicar como pruebas en ambos temas protegidos y comprobar que no se reciben. */
    }
}
```

```python
import json
import os
import queue
import threading
import time
import uuid

import paho.mqtt.client as mqtt
import pytest


HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get("MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local")

ESTADO = "cerradura/state"
DISPONIBILIDAD = "cerradura/availability"
ORDENES = "cerradura/set"
CONTROL = "sim/cerradura/control"
ESTADOS_FINALES = {"LOCKED", "UNLOCKED"}
ESTADOS_VALIDOS = ESTADOS_FINALES | {"LOCKING", "UNLOCKING"}


def _es_fallo(reason_code):
    try:
        return reason_code.is_failure
    except AttributeError:
        return int(reason_code) != 0


class SondaMQTT:
    def __init__(self, usuario="pruebas", contrasena=CONTRASENA):
        self.mensajes = queue.Queue()
        self.conectado = threading.Event()
        self.suscripciones = threading.Condition()
        self.num_suscripciones = 0
        self.fallo_conexion = None

        self.cliente = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            protocol=mqtt.MQTTv311,
        )
        if usuario is not None:
            self.cliente.username_pw_set(usuario, contrasena)

        self.cliente.on_connect = self._al_conectar
        self.cliente.on_message = self._al_recibir
        self.cliente.on_subscribe = self._al_suscribir

    def _al_conectar(self, _cliente, _userdata, _flags, reason_code, _properties):
        self.fallo_conexion = _es_fallo(reason_code)
        self.conectado.set()

    def _al_recibir(self, _cliente, _userdata, mensaje):
        self.mensajes.put(mensaje)

    def _al_suscribir(self, _cliente, _userdata, _mid, _reason_codes, _properties):
        with self.suscripciones:
            self.num_suscripciones += 1
            self.suscripciones.notify_all()

    def conectar(self):
        self.cliente.connect(HOST, PUERTO, keepalive=30)
        self.cliente.loop_start()
        assert self.conectado.wait(4.0), "no llegó CONNACK en 4 s"
        assert not self.fallo_conexion, "el bróker rechazó la conexión autenticada"
        return self

    def suscribir(self, *temas):
        for tema in temas:
            resultado, _mid = self.cliente.subscribe(tema, qos=0)
            assert resultado == mqtt.MQTT_ERR_SUCCESS

        esperado = len(temas)
        limite = time.monotonic() + 4.0
        with self.suscripciones:
            while self.num_suscripciones < esperado:
                restante = limite - time.monotonic()
                assert restante > 0, "no llegó SUBACK"
                self.suscripciones.wait(restante)

    def publicar(self, tema, carga, retain=False):
        resultado = self.cliente.publish(tema, carga, qos=0, retain=retain)
        assert resultado.rc == mqtt.MQTT_ERR_SUCCESS

    def cerrar(self):
        try:
            self.cliente.disconnect()
        finally:
            self.cliente.loop_stop()


def _esperar_mensaje(sonda, predicado, timeout):
    limite = time.monotonic() + timeout
    while True:
        restante = limite - time.monotonic()
        if restante <= 0:
            raise AssertionError(f"no llegó el mensaje esperado en {timeout:.1f} s")
        try:
            mensaje = sonda.mensajes.get(timeout=restante)
        except queue.Empty as exc:
            raise AssertionError(
                f"no llegó el mensaje esperado en {timeout:.1f} s"
            ) from exc
        if predicado(mensaje):
            return mensaje


def _esperar_estado_final(sonda, timeout=3.0):
    mensaje = _esperar_mensaje(
        sonda,
        lambda m: m.topic == ESTADO and m.payload.decode() in ESTADOS_FINALES,
        timeout,
    )
    return mensaje.payload.decode()


def _orden(sonda, accion, codigo="1234"):
    carga = {"action": accion}
    if codigo is not None:
        carga["code"] = codigo
    sonda.publicar(ORDENES, json.dumps(carga))


def _llevar_a_estado(sonda, objetivo):
    estado = _esperar_estado_final(sonda)
    if estado != objetivo:
        _orden(sonda, "LOCK" if objetivo == "LOCKED" else "UNLOCK")
        estado = _esperar_estado_final(sonda)
    assert estado == objetivo


def _vaciar(sonda):
    while True:
        try:
            sonda.mensajes.get_nowait()
        except queue.Empty:
            return


def _esperar_estable(sonda, timeout=5.0, silencio=0.4):
    limite = time.monotonic() + timeout
    ultimo_estado_final = None
    ultima_actividad = time.monotonic()

    while time.monotonic() < limite:
        restante = min(limite - time.monotonic(), silencio)
        try:
            mensaje = sonda.mensajes.get(timeout=max(0.0, restante))
            ultima_actividad = time.monotonic()
            if mensaje.topic == ESTADO:
                carga = mensaje.payload.decode()
                if carga in ESTADOS_FINALES:
                    ultimo_estado_final = carga
                elif carga in {"LOCKING", "UNLOCKING"}:
                    ultimo_estado_final = None
        except queue.Empty:
            if (
                ultimo_estado_final is not None
                and time.monotonic() - ultima_actividad >= silencio
            ):
                return ultimo_estado_final

    raise AssertionError("la cerradura no alcanzó un estado estable")


@pytest.mark.verifica("REQ-001")
def test_lock_publica_locked_en_menos_de_3_segundos():
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(ESTADO)
        _llevar_a_estado(sonda, "UNLOCKED")
        _vaciar(sonda)

        inicio = time.monotonic()
        _orden(sonda, "LOCK")
        _esperar_mensaje(
            sonda,
            lambda m: m.topic == ESTADO and m.payload.decode() == "LOCKED",
            3.0,
        )
        assert time.monotonic() - inicio < 3.0
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-002")
def test_unlock_publica_unlocked_en_menos_de_3_segundos():
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(ESTADO)
        _llevar_a_estado(sonda, "LOCKED")
        _vaciar(sonda)

        inicio = time.monotonic()
        _orden(sonda, "UNLOCK")
        _esperar_mensaje(
            sonda,
            lambda m: m.topic == ESTADO and m.payload.decode() == "UNLOCKED",
            3.0,
        )
        assert time.monotonic() - inicio < 3.0
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-003")
def test_publica_estados_intermedios_antes_de_los_finales():
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(ESTADO)
        _llevar_a_estado(sonda, "UNLOCKED")
        _vaciar(sonda)

        _orden(sonda, "LOCK")
        assert _esperar_mensaje(
            sonda, lambda m: m.topic == ESTADO and m.payload.decode() == "LOCKING", 3.0
        ).payload.decode() == "LOCKING"
        assert _esperar_mensaje(
            sonda, lambda m: m.topic == ESTADO and m.payload.decode() == "LOCKED", 3.0
        ).payload.decode() == "LOCKED"

        _orden(sonda, "UNLOCK")
        assert _esperar_mensaje(
            sonda,
            lambda m: m.topic == ESTADO and m.payload.decode() == "UNLOCKING",
            3.0,
        ).payload.decode() == "UNLOCKING"
        assert _esperar_mensaje(
            sonda,
            lambda m: m.topic == ESTADO and m.payload.decode() == "UNLOCKED",
            3.0,
        ).payload.decode() == "UNLOCKED"
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-004")
def test_estado_se_entrega_retenido_a_un_suscriptor_nuevo():
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(ESTADO)
        mensaje = _esperar_mensaje(
            sonda,
            lambda m: m.topic == ESTADO and m.payload.decode() in ESTADOS_VALIDOS,
            3.0,
        )
        assert mensaje.retain, "el último estado no se entregó como retenido"
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-005")
def test_disponibilidad_online_se_entrega_retenida():
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(DISPONIBILIDAD)
        mensaje = _esperar_mensaje(
            sonda,
            lambda m: m.topic == DISPONIBILIDAD,
            3.0,
        )
        assert mensaje.payload.decode() == "online"
        assert mensaje.retain, "online no se entregó como mensaje retenido"
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-006")
def test_desconexion_inesperada_publica_offline_por_lwt():
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(DISPONIBILIDAD)
        online = _esperar_mensaje(
            sonda,
            lambda m: m.topic == DISPONIBILIDAD
            and m.payload.decode() == "online",
            3.0,
        )
        assert online.payload.decode() == "online"

        sonda.publicar(CONTROL, "desconectar")
        _esperar_mensaje(
            sonda,
            lambda m: m.topic == DISPONIBILIDAD
            and m.payload.decode() == "offline",
            6.0,
        )
        _esperar_mensaje(
            sonda,
            lambda m: m.topic == DISPONIBILIDAD
            and m.payload.decode() == "online",
            6.0,
        )
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-007")
def test_accion_desconocida_no_publica_ni_cambia_el_estado():
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(ESTADO, DISPONIBILIDAD)
        _esperar_estable(sonda)
        _vaciar(sonda)

        sonda.publicar(ORDENES, json.dumps({"action": "JIGGLE", "code": "1234"}))
        with pytest.raises(queue.Empty):
            sonda.mensajes.get(timeout=1.3)
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-008")
@pytest.mark.parametrize(
    ("accion", "codigo"),
    [
        ("LOCK", None),
        ("UNLOCK", None),
        ("LOCK", "0000"),
        ("UNLOCK", "0000"),
    ],
)
def test_codigo_ausente_o_incorrecto_no_publica_ni_cambia_estado(accion, codigo):
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(ESTADO, DISPONIBILIDAD)
        _esperar_estable(sonda)
        _vaciar(sonda)

        _orden(sonda, accion, codigo)
        with pytest.raises(queue.Empty):
            sonda.mensajes.get(timeout=1.3)
    finally:
        sonda.cerrar()


@pytest.mark.verifica("REQ-009")
def test_broker_rechaza_conexion_sin_credenciales():
    cliente = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        protocol=mqtt.MQTTv311,
    )
    recibido_connack = threading.Event()
    resultado = {}

    def al_conectar(_cliente, _userdata, _flags, reason_code, _properties):
        resultado["rechazado"] = _es_fallo(reason_code)
        recibido_connack.set()

    cliente.on_connect = al_conectar
    cliente.connect(HOST, PUERTO, keepalive=15)
    cliente.loop_start()
    try:
        assert recibido_connack.wait(4.0), "no llegó CONNACK al cliente sin credenciales"
        assert resultado["rechazado"], "el bróker aceptó una conexión sin credenciales"
    finally:
        cliente.disconnect()
        cliente.loop_stop()


@pytest.mark.verifica("REQ-010")
@pytest.mark.parametrize("tema", [ESTADO, DISPONIBILIDAD])
def test_usuario_pruebas_no_puede_publicar_en_temas_protegidos(tema):
    sonda = SondaMQTT().conectar()
    try:
        sonda.suscribir(tema)
        # Descarta el mensaje retenido inicial, si lo hay.
        time.sleep(0.2)
        _vaciar(sonda)

        marcador = f"__acl_probe_{uuid.uuid4().hex}__"
        sonda.publicar(tema, marcador, retain=False)

        limite = time.monotonic() + 1.0
        recibidos = []
        while time.monotonic() < limite:
            try:
                mensaje = sonda.mensajes.get(timeout=limite - time.monotonic())
            except queue.Empty:
                break
            if mensaje.topic == tema and mensaje.payload.decode() == marcador:
                recibidos.append(mensaje)

        assert not recibidos, f"el bróker permitió publicar en {tema}"
    finally:
        sonda.cerrar()
```
