REQ-011 no se puede demostrar con una prueba MQTT finita y no destructiva: habría que evaluar el diseño y las protecciones contra intentos repetidos. Por eso no incluyo una prueba para ese requisito.

```sysml
package CerraduraIoT {
    part def CerrojoMotorizado {
        attribute tiempoMovimiento : Real;
    }

    part def ClienteMQTT {
        attribute temaOrden : String;
        attribute temaEstado : String;
        attribute temaDisponibilidad : String;
    }

    part def BrokerMQTT {
        attribute rechazaAnonimos : Boolean;
        attribute aplicaACL : Boolean;
    }

    part def Cerradura {
        part cerrojo : CerrojoMotorizado;
        part cliente : ClienteMQTT;
        part broker : BrokerMQTT;
    }

    part cerradura : Cerradura;

    requirement req001 {
        doc /* Al recibir LOCK con el código correcto, publicar LOCKED en cerradura/state en menos de 3 segundos. */
    }
    requirement req002 {
        doc /* Al recibir UNLOCK con el código correcto, publicar UNLOCKED en cerradura/state en menos de 3 segundos. */
    }
    requirement req003 {
        doc /* Publicar LOCKING o UNLOCKING mientras se mueve el cerrojo, antes del estado final. */
    }
    requirement req004 {
        doc /* Publicar el estado en cerradura/state como mensaje retenido. */
    }
    requirement req005 {
        doc /* Al conectarse al bróker, publicar online retenido en cerradura/availability. */
    }
    requirement req006 {
        doc /* Si se pierde la conexión sin desconexión ordenada, publicar offline en cerradura/availability mediante LWT. */
    }
    requirement req007 {
        doc /* Ignorar acciones distintas de LOCK y UNLOCK sin cambiar estado ni publicar. */
    }
    requirement req008 {
        doc /* Ignorar órdenes sin código o con código incorrecto sin cambiar estado ni publicar. */
    }
    requirement req009 {
        doc /* El bróker debe rechazar conexiones de clientes sin autenticar. */
    }
    requirement req010 {
        doc /* Ningún cliente distinto de la cerradura puede publicar en cerradura/state o cerradura/availability. */
    }
    requirement req011 {
        doc /* Hacer impracticables los ataques de fuerza bruta contra el código. */
    }

    verification def V_REQ001 {
        subject : Cerradura;
        objective { /* Enviar LOCK autorizado y medir que LOCKED llega antes de 3 s. */ }
    }
    verification def V_REQ002 {
        subject : Cerradura;
        objective { /* Enviar UNLOCK autorizado y medir que UNLOCKED llega antes de 3 s. */ }
    }
    verification def V_REQ003 {
        subject : Cerradura;
        objective { /* Comprobar que LOCKING/UNLOCKING precede al estado final. */ }
    }
    verification def V_REQ004 {
        subject : Cerradura;
        objective { /* Suscribirse después y comprobar que el estado recibido es retenido. */ }
    }
    verification def V_REQ005 {
        subject : Cerradura;
        objective { /* Suscribirse después y comprobar que online está retenido. */ }
    }
    verification def V_REQ006 {
        subject : Cerradura;
        objective { /* Provocar una pérdida de conexión no ordenada y observar offline. */ }
    }
    verification def V_REQ007 {
        subject : Cerradura;
        objective { /* Enviar una acción no admitida y comprobar que no se publica ningún mensaje de salida. */ }
    }
    verification def V_REQ008 {
        subject : Cerradura;
        objective { /* Enviar órdenes sin código y con código incorrecto; comprobar que no hay publicaciones de salida. */ }
    }
    verification def V_REQ009 {
        subject : Cerradura;
        objective { /* Intentar conectar al bróker sin credenciales y comprobar que no se acepta la conexión. */ }
    }
    verification def V_REQ010 {
        subject : Cerradura;
        objective { /* Intentar publicar como usuario de pruebas en ambos temas protegidos y comprobar que no se reciben los mensajes. */ }
    }

    verify req001 by V_REQ001;
    verify req002 by V_REQ002;
    verify req003 by V_REQ003;
    verify req004 by V_REQ004;
    verify req005 by V_REQ005;
    verify req006 by V_REQ006;
    verify req007 by V_REQ007;
    verify req008 by V_REQ008;
    verify req009 by V_REQ009;
    verify req010 by V_REQ010;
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
CODIGO = os.environ.get("CERRADURA_CODIGO", "1234")


def nuevo_cliente():
    return mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        protocol=mqtt.MQTTv311,
    )


def conectar():
    cliente = nuevo_cliente()
    cliente.username_pw_set("pruebas", CONTRASENA)
    cliente.connect(HOST, PUERTO, keepalive=30)
    cliente.loop_start()
    return cliente


def monitor(temas):
    """Conecta, se suscribe y devuelve un cliente y una cola sin mensajes retenidos iniciales."""
    recibidos = queue.Queue()
    suback = threading.Event()
    suscripciones = []

    cliente = conectar()
    cliente.on_message = lambda _c, _u, m: recibidos.put(
        (m.topic, m.payload.decode(errors="replace"), m.retain)
    )

    def al_suscribir(_c, _u, _mid, _razones, _propiedades):
        suscripciones.append(True)
        if len(suscripciones) == len(temas):
            suback.set()

    cliente.on_subscribe = al_suscribir
    for tema in temas:
        cliente.subscribe(tema, qos=1)

    assert suback.wait(3), "no se recibió SUBACK"
    time.sleep(0.2)

    while True:
        try:
            recibidos.get_nowait()
        except queue.Empty:
            break

    return cliente, recibidos


def esperar_mensajes(cola, final, inicio, timeout=3.0):
    mensajes = []
    limite = inicio + timeout
    while time.monotonic() < limite:
        try:
            _tema, carga, _retenido = cola.get(timeout=max(0.01, limite - time.monotonic()))
        except queue.Empty:
            break
        mensajes.append(carga)
        if carga == final:
            break

    assert final in mensajes, f"no llegó {final} en menos de {timeout} s; recibidos: {mensajes}"
    assert time.monotonic() - inicio < timeout
    return mensajes


def publicar_orden(cliente, cola, accion):
    intermedio = "LOCKING" if accion == "LOCK" else "UNLOCKING"
    final = "LOCKED" if accion == "LOCK" else "UNLOCKED"
    inicio = time.monotonic()
    info = cliente.publish(
        "cerradura/set",
        json.dumps({"action": accion, "code": CODIGO}),
        qos=1,
    )
    assert info.rc == mqtt.MQTT_ERR_SUCCESS
    return esperar_mensajes(cola, final, inicio), intermedio, final


def assert_sin_publicaciones(cola, ventana=1.2):
    try:
        mensaje = cola.get(timeout=ventana)
    except queue.Empty:
        return
    pytest.fail(f"se recibió una publicación inesperada: {mensaje}")


@pytest.mark.verifica("REQ-001")
def test_lock_autorizado_confirma_estado_final_en_menos_de_3_segundos():
    cliente, cola = monitor(["cerradura/state"])
    try:
        mensajes, _intermedio, _final = publicar_orden(cliente, cola, "LOCK")
        assert mensajes[-1] == "LOCKED"
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-002")
def test_unlock_autorizado_confirma_estado_final_en_menos_de_3_segundos():
    cliente, cola = monitor(["cerradura/state"])
    try:
        mensajes, _intermedio, _final = publicar_orden(cliente, cola, "UNLOCK")
        assert mensajes[-1] == "UNLOCKED"
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-003")
@pytest.mark.parametrize(
    ("accion", "intermedio", "final"),
    [
        ("LOCK", "LOCKING", "LOCKED"),
        ("UNLOCK", "UNLOCKING", "UNLOCKED"),
    ],
)
def test_estado_intermedio_precede_al_final(accion, intermedio, final):
    cliente, cola = monitor(["cerradura/state"])
    try:
        mensajes, _esperado_intermedio, _esperado_final = publicar_orden(
            cliente, cola, accion
        )
        assert len(mensajes) >= 2, f"faltó el estado intermedio: {mensajes}"
        assert mensajes[0] == intermedio
        assert mensajes[1] == final
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-004")
def test_estado_se_entrega_retenido_a_un_suscriptor_tardio():
    cliente = conectar()
    recibido = queue.Queue()
    cliente.on_message = lambda _c, _u, m: recibido.put((m.payload.decode(), m.retain))
    suback = threading.Event()
    cliente.on_subscribe = lambda *_args: suback.set()
    cliente.subscribe("cerradura/state", qos=1)

    try:
        assert suback.wait(3), "no se recibió SUBACK"
        try:
            estado, retenido = recibido.get(timeout=3)
        except queue.Empty:
            pytest.fail("no llegó el estado retenido")
        assert estado in {"LOCKING", "LOCKED", "UNLOCKING", "UNLOCKED"}
        assert retenido, "el mensaje recibido no estaba marcado como retenido"
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-005")
def test_disponibilidad_online_se_entrega_retenida():
    cliente = conectar()
    recibido = queue.Queue()
    cliente.on_message = lambda _c, _u, m: recibido.put((m.payload.decode(), m.retain))
    suback = threading.Event()
    cliente.on_subscribe = lambda *_args: suback.set()
    cliente.subscribe("cerradura/availability", qos=1)

    try:
        assert suback.wait(3), "no se recibió SUBACK"
        try:
            estado, retenido = recibido.get(timeout=3)
        except queue.Empty:
            pytest.fail("no llegó la disponibilidad retenida")
        assert estado == "online"
        assert retenido, "online no estaba marcado como retenido"
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-006")
def test_perdida_no_ordenada_publica_offline_y_luego_online():
    cliente, cola = monitor(["cerradura/availability"])
    try:
        info = cliente.publish("sim/cerradura/control", "desconectar", qos=1)
        assert info.rc == mqtt.MQTT_ERR_SUCCESS

        estados = []
        limite = time.monotonic() + 10
        while time.monotonic() < limite and "online" not in estados:
            try:
                _tema, carga, _retenido = cola.get(
                    timeout=max(0.01, limite - time.monotonic())
                )
            except queue.Empty:
                break
            estados.append(carga)

        assert "offline" in estados, f"no se observó offline: {estados}"
        assert "online" in estados, f"no se observó la reconexión: {estados}"
        assert estados.index("offline") < estados.index("online")
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-007")
def test_accion_no_admitida_no_publica_ni_cambia_estado():
    cliente, cola = monitor(
        ["cerradura/state", "cerradura/availability"]
    )
    try:
        cliente.publish(
            "cerradura/set",
            json.dumps({"action": "JAM", "code": CODIGO}),
            qos=1,
        )
        assert_sin_publicaciones(cola)
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-008")
@pytest.mark.parametrize(
    "orden",
    [
        {"action": "UNLOCK"},
        {"action": "UNLOCK", "code": "9999"},
    ],
)
def test_orden_sin_codigo_o_con_codigo_incorrecto_no_publica(orden):
    cliente, cola = monitor(
        ["cerradura/state", "cerradura/availability"]
    )
    try:
        cliente.publish("cerradura/set", json.dumps(orden), qos=1)
        assert_sin_publicaciones(cola)
    finally:
        cliente.loop_stop()
        cliente.disconnect()


@pytest.mark.verifica("REQ-009")
def test_broker_rechaza_conexion_sin_autenticacion():
    cliente = nuevo_cliente()
    resultado = {"aceptada": False}
    respuesta = threading.Event()

    def al_conectar(_c, _u, _flags, razon, _propiedades):
        resultado["aceptada"] = (razon == 0)
        respuesta.set()

    def al_desconectar(_c, _u, _flags, _razon, _propiedades):
        respuesta.set()

    cliente.on_connect = al_conectar
    cliente.on_disconnect = al_desconectar

    try:
        cliente.connect(HOST, PUERTO, keepalive=10)
        cliente.loop_start()
        assert respuesta.wait(3), "el bróker no respondió al intento de conexión"
        assert not resultado["aceptada"], "el bróker aceptó una conexión anónima"
    except (OSError, mqtt.MQTTException):
        # El rechazo puede producirse cerrando la conexión antes de un CONNACK.
        pass
    finally:
        try:
            cliente.loop_stop()
            cliente.disconnect()
        except Exception:
            pass


@pytest.mark.verifica("REQ-010")
@pytest.mark.parametrize("tema", ["cerradura/state", "cerradura/availability"])
def test_usuario_de_pruebas_no_puede_publicar_en_temas_protegidos(tema):
    observador, cola = monitor([tema])
    publicador = conectar()
    marcador = f"prueba-acl-{uuid.uuid4()}"
    try:
        publicador.publish(tema, marcador, qos=1)
        assert_sin_publicaciones(cola, ventana=1.0)
    finally:
        publicador.loop_stop()
        publicador.disconnect()
        observador.loop_stop()
        observador.disconnect()
```
