REQ-011 no se puede verificar de forma concluyente por MQTT con la especificación dada: no define un límite de intentos, una política de bloqueo ni otra conducta observable para medir la resistencia a fuerza bruta. Por eso se incluye como requisito en el modelo, pero no tiene prueba asociada.

```sysml
package ModeloCerradura {

    part def Cerrojo {
        attribute estado : String;
        attribute tiempoMovimientoAproximado : Real;
    }

    part def ClienteMQTT {
        attribute brokerAutenticaClientes : Boolean;
        attribute aplicaACL : Boolean;
    }

    part def Cerradura {
        part cerrojo : Cerrojo;
        part clienteMQTT : ClienteMQTT;
    }

    requirement def <'REQ-001'> Req001 {
        doc /* LOCK con código correcto produce LOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def <'REQ-002'> Req002 {
        doc /* UNLOCK con código correcto produce UNLOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def <'REQ-003'> Req003 {
        doc /* Se publica LOCKING o UNLOCKING antes del estado final correspondiente. */
    }
    requirement def <'REQ-004'> Req004 {
        doc /* El estado en cerradura/state se publica retenido. */
    }
    requirement def <'REQ-005'> Req005 {
        doc /* Al conectarse, se publica online retenido en cerradura/availability. */
    }
    requirement def <'REQ-006'> Req006 {
        doc /* Una pérdida no ordenada de conexión causa la publicación de offline. */
    }
    requirement def <'REQ-007'> Req007 {
        doc /* Se ignoran acciones distintas de LOCK y UNLOCK, sin cambiar ni publicar estado. */
    }
    requirement def <'REQ-008'> Req008 {
        doc /* Se ignoran órdenes sin código o con código incorrecto, sin cambiar ni publicar estado. */
    }
    requirement def <'REQ-009'> Req009 {
        doc /* El bróker rechaza conexiones de clientes sin autenticación. */
    }
    requirement def <'REQ-010'> Req010 {
        doc /* Ningún cliente distinto de cerradura puede publicar en state o availability. */
    }
    requirement def <'REQ-011'> Req011 {
        doc /* Los ataques de fuerza bruta contra el código son impracticables. */
    }

    part cerradura : Cerradura;

    verification def VerificaREQ001 {
        subject sut : Cerradura;
        objective {
            doc /* Publicar LOCK válido y medir que LOCKED llega antes de 3 s. */
        }
    }
    verification def VerificaREQ002 {
        subject sut : Cerradura;
        objective {
            doc /* Publicar UNLOCK válido y medir que UNLOCKED llega antes de 3 s. */
        }
    }
    verification def VerificaREQ003 {
        subject sut : Cerradura;
        objective {
            doc /* Comprobar el orden del estado intermedio y el estado final en ambos movimientos. */
        }
    }
    verification def VerificaREQ004 {
        subject sut : Cerradura;
        objective {
            doc /* Suscribirse después de la publicación y comprobar la entrega retenida del último estado. */
        }
    }
    verification def VerificaREQ005 {
        subject sut : Cerradura;
        objective {
            doc /* Suscribirse a availability y comprobar que online llega como mensaje retenido. */
        }
    }
    verification def VerificaREQ006 {
        subject sut : Cerradura;
        objective {
            doc /* Activar la desconexión no ordenada del banco y observar offline en availability. */
        }
    }
    verification def VerificaREQ007 {
        subject sut : Cerradura;
        objective {
            doc /* Enviar una acción desconocida y comprobar que no se publica ningún estado. */
        }
    }
    verification def VerificaREQ008 {
        subject sut : Cerradura;
        objective {
            doc /* Enviar órdenes sin código y con código incorrecto; comprobar que no se publica estado. */
        }
    }
    verification def VerificaREQ009 {
        subject sut : Cerradura;
        objective {
            doc /* Intentar conectar al bróker sin credenciales y comprobar el rechazo de autenticación. */
        }
    }
    verification def VerificaREQ010 {
        subject sut : Cerradura;
        objective {
            doc /* Intentar publicar como usuario de pruebas en ambos temas y comprobar que no se acepta. */
        }
    }

    verify Req001 by VerificaREQ001;
    verify Req002 by VerificaREQ002;
    verify Req003 by VerificaREQ003;
    verify Req004 by VerificaREQ004;
    verify Req005 by VerificaREQ005;
    verify Req006 by VerificaREQ006;
    verify Req007 by VerificaREQ007;
    verify Req008 by VerificaREQ008;
    verify Req009 by VerificaREQ009;
    verify Req010 by VerificaREQ010;

    // REQ-011 no tiene verificación MQTT: no se especifica una política observable
    // de limitación de intentos o bloqueo que permita evaluar la fuerza bruta.
}
```

```python
import os
import queue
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


def crear_cliente(*, autenticar=True):
    cliente = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"pruebas-cerradura-{uuid.uuid4().hex[:10]}",
        protocol=mqtt.MQTTv311,
    )
    if autenticar:
        cliente.username_pw_set("pruebas", CONTRASENA)

    mensajes = queue.Queue()
    cliente.on_message = lambda _c, _u, m: mensajes.put(
        (m.topic, m.payload.decode(), m.retain)
    )
    cliente.connect(HOST, PUERTO)
    cliente.loop_start()
    return cliente, mensajes


def cerrar_cliente(cliente):
    try:
        cliente.disconnect()
    finally:
        cliente.loop_stop()


def suscribir(cliente, tema):
    confirmado = threading.Event()

    def al_suscribir(_cliente, _usuario, _mid, _razones, _propiedades):
        confirmado.set()

    cliente.on_subscribe = al_suscribir
    resultado, _mid = cliente.subscribe(tema)
    assert resultado == mqtt.MQTT_ERR_SUCCESS
    assert confirmado.wait(2.0), f"no se confirmó la suscripción a {tema}"


def recibir(mensajes, timeout):
    try:
        return mensajes.get(timeout=timeout)
    except queue.Empty:
        return None


def vaciar(mensajes):
    while True:
        try:
            mensajes.get_nowait()
        except queue.Empty:
            return


def esperar_estado(mensajes, esperado, timeout):
    fin = time.monotonic() + timeout
    recibidos = []
    while time.monotonic() < fin:
        mensaje = recibir(mensajes, max(0.01, fin - time.monotonic()))
        if mensaje is None:
            break
        recibidos.append(mensaje)
        if mensaje[1] == esperado:
            return recibidos
    return recibidos


@pytest.mark.verifica("REQ-001")
@pytest.mark.verifica("REQ-003")
@pytest.mark.verifica("REQ-004")
def test_lock_publica_transicion_final_y_estado_retenido():
    cliente, mensajes = crear_cliente()
    try:
        suscribir(cliente, "cerradura/state")
        assert recibir(mensajes, 2.0) is not None, "no llegó el estado retenido inicial"
        vaciar(mensajes)

        inicio = time.monotonic()
        cliente.publish(
            "cerradura/set",
            '{"action":"LOCK","code":"1234"}',
            qos=1,
        )
        estados = esperar_estado(mensajes, "LOCKED", 2.8)
        duracion = time.monotonic() - inicio

        valores = [mensaje[1] for mensaje in estados]
        assert "LOCKED" in valores, "no llegó LOCKED"
        assert duracion < 3.0, f"LOCKED tardó {duracion:.2f} s"
        assert "LOCKING" in valores, "no se publicó LOCKING antes del estado final"
        assert valores.index("LOCKING") < valores.index("LOCKED")

        tardio, mensajes_tardios = crear_cliente()
        try:
            suscribir(tardio, "cerradura/state")
            retenido = recibir(mensajes_tardios, 2.0)
            assert retenido is not None
            assert retenido[1] == "LOCKED"
            assert retenido[2], "el último estado no se entregó como retenido"
        finally:
            cerrar_cliente(tardio)
    finally:
        cerrar_cliente(cliente)


@pytest.mark.verifica("REQ-002")
@pytest.mark.verifica("REQ-003")
def test_unlock_publica_transicion_y_estado_final():
    cliente, mensajes = crear_cliente()
    try:
        suscribir(cliente, "cerradura/state")
        assert recibir(mensajes, 2.0) is not None, "no llegó el estado retenido inicial"
        vaciar(mensajes)

        inicio = time.monotonic()
        cliente.publish(
            "cerradura/set",
            '{"action":"UNLOCK","code":"1234"}',
            qos=1,
        )
        estados = esperar_estado(mensajes, "UNLOCKED", 2.8)
        duracion = time.monotonic() - inicio

        valores = [mensaje[1] for mensaje in estados]
        assert "UNLOCKED" in valores, "no llegó UNLOCKED"
        assert duracion < 3.0, f"UNLOCKED tardó {duracion:.2f} s"
        assert "UNLOCKING" in valores, "no se publicó UNLOCKING antes del estado final"
        assert valores.index("UNLOCKING") < valores.index("UNLOCKED")
    finally:
        cerrar_cliente(cliente)


@pytest.mark.verifica("REQ-005")
def test_availability_online_se_entrega_retenido():
    cliente, mensajes = crear_cliente()
    try:
        suscribir(cliente, "cerradura/availability")
        recibido = recibir(mensajes, 2.0)
        assert recibido is not None, "no llegó availability"
        assert recibido[1] == "online"
        assert recibido[2], "online no se entregó como mensaje retenido"
    finally:
        cerrar_cliente(cliente)


@pytest.mark.verifica("REQ-006")
def test_perdida_no_ordenada_publica_offline_retenido():
    cliente, mensajes = crear_cliente()
    try:
        suscribir(cliente, "cerradura/availability")
        assert recibir(mensajes, 2.0) is not None, "no llegó availability inicial"
        vaciar(mensajes)

        cliente.publish("sim/cerradura/control", "desconectar", qos=1)
        estados = esperar_estado(mensajes, "offline", 5.0)
        assert any(mensaje[1] == "offline" for mensaje in estados), (
            "no llegó offline tras la desconexión no ordenada"
        )

        tardio, mensajes_tardios = crear_cliente()
        try:
            suscribir(tardio, "cerradura/availability")
            retenido = recibir(mensajes_tardios, 1.5)
            assert retenido is not None
            assert retenido[1] == "offline"
            assert retenido[2], "offline no se entregó como mensaje retenido"
        finally:
            cerrar_cliente(tardio)
    finally:
        cerrar_cliente(cliente)


@pytest.mark.verifica("REQ-007")
def test_accion_desconocida_no_publica_estado():
    cliente, mensajes = crear_cliente()
    try:
        suscribir(cliente, "cerradura/state")
        assert recibir(mensajes, 2.0) is not None, "no llegó el estado retenido inicial"
        vaciar(mensajes)

        cliente.publish(
            "cerradura/set",
            '{"action":"OPEN","code":"1234"}',
            qos=1,
        )
        assert recibir(mensajes, 1.0) is None, (
            "se publicó un estado tras una acción desconocida"
        )
    finally:
        cerrar_cliente(cliente)


@pytest.mark.verifica("REQ-008")
def test_orden_sin_codigo_o_con_codigo_incorrecto_no_publica_estado():
    cliente, mensajes = crear_cliente()
    try:
        suscribir(cliente, "cerradura/state")
        assert recibir(mensajes, 2.0) is not None, "no llegó el estado retenido inicial"
        vaciar(mensajes)

        ordenes = (
            '{"action":"LOCK"}',
            '{"action":"UNLOCK","code":"9999"}',
        )
        for orden in ordenes:
            cliente.publish("cerradura/set", orden, qos=1)
            assert recibir(mensajes, 0.7) is None, (
                f"se publicó un estado tras la orden no autorizada: {orden}"
            )
    finally:
        cerrar_cliente(cliente)


@pytest.mark.verifica("REQ-009")
def test_broker_rechaza_conexion_sin_credenciales():
    cliente = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"pruebas-sin-auth-{uuid.uuid4().hex[:10]}",
        protocol=mqtt.MQTTv311,
    )
    conectado = threading.Event()
    razones = []

    def al_conectar(_cliente, _usuario, _flags, razon, _propiedades):
        razones.append(razon)
        conectado.set()

    cliente.on_connect = al_conectar
    try:
        cliente.connect(HOST, PUERTO)
        cliente.loop_start()
        assert conectado.wait(3.0), "el bróker no respondió al intento sin credenciales"
        assert razones and razones[0].is_failure, (
            "el bróker aceptó una conexión sin credenciales"
        )
    finally:
        if cliente.is_connected():
            cliente.disconnect()
        cliente.loop_stop()


@pytest.mark.verifica("REQ-010")
def test_usuario_pruebas_no_puede_publicar_en_temas_de_salida():
    cliente, mensajes = crear_cliente()
    try:
        for tema in ("cerradura/state", "cerradura/availability"):
            suscribir(cliente, tema)
            # La suscripción puede entregar el último valor retenido.
            recibir(mensajes, 1.0)
            vaciar(mensajes)

            marcador = f"PUBLICACION_NO_AUTORIZADA-{uuid.uuid4().hex}"
            cliente.publish(tema, marcador, qos=1, retain=False)
            recibido = recibir(mensajes, 0.6)
            assert recibido is None or recibido[1] != marcador, (
                f"se aceptó una publicación no autorizada en {tema}"
            )

            # Comprobar también que el intento retained no reemplaza el retenido.
            cliente.publish(tema, marcador, qos=1, retain=True)
            tardio, mensajes_tardios = crear_cliente()
            try:
                suscribir(tardio, tema)
                recibidos = []
                fin = time.monotonic() + 0.8
                while time.monotonic() < fin:
                    mensaje = recibir(
                        mensajes_tardios,
                        max(0.01, fin - time.monotonic()),
                    )
                    if mensaje is None:
                        break
                    recibidos.append(mensaje)
                assert all(mensaje[1] != marcador for mensaje in recibidos), (
                    f"el intento no autorizado alteró el retenido de {tema}"
                )
            finally:
                cerrar_cliente(tardio)
    finally:
        cerrar_cliente(cliente)
```
