REQ-011 no puede verificarse de forma concluyente solo por MQTT: no especifica un umbral observable de intentos ni una política de limitación, y “impracticable” requiere evaluar la resistencia a fuerza bruta. Por eso no incluyo una prueba para ese requisito.

```sysml
package ModeloCerradura {
    part def CerrojoMotorizado {
        attribute tiempoMovimientoAprox : Real = 1.0;
    }

    part def ClienteMQTT {
        attribute temaOrden : String = "cerradura/set";
        attribute temaEstado : String = "cerradura/state";
        attribute temaDisponibilidad : String = "cerradura/availability";
    }

    part def CerraduraInteligente {
        part cerrojo : CerrojoMotorizado;
        part clienteMQTT : ClienteMQTT;
        attribute codigoLongitud : Integer = 4;
    }

    part cerradura : CerraduraInteligente;

    requirement def REQ001 {
        doc /* LOCK con código correcto produce LOCKED en menos de 3 segundos. */
    }
    requirement def REQ002 {
        doc /* UNLOCK con código correcto produce UNLOCKED en menos de 3 segundos. */
    }
    requirement def REQ003 {
        doc /* Publica LOCKING o UNLOCKING antes del estado final correspondiente. */
    }
    requirement def REQ004 {
        doc /* Los estados de cerradura se publican retenidos en cerradura/state. */
    }
    requirement def REQ005 {
        doc /* Al conectarse, publica online retenido en cerradura/availability. */
    }
    requirement def REQ006 {
        doc /* Una desconexión inesperada provoca la publicación de offline. */
    }
    requirement def REQ007 {
        doc /* Ignora acciones distintas de LOCK y UNLOCK, sin publicar cambios. */
    }
    requirement def REQ008 {
        doc /* Ignora órdenes sin código o con código incorrecto, sin publicar cambios. */
    }
    requirement def REQ009 {
        doc /* El bróker rechaza conexiones sin autenticación. */
    }
    requirement def REQ010 {
        doc /* Otros clientes no pueden publicar en state ni availability. */
    }
    requirement def REQ011 {
        doc /* Los ataques de fuerza bruta contra el código son impracticables. */
    }

    requirement req001 : REQ001;
    requirement req002 : REQ002;
    requirement req003 : REQ003;
    requirement req004 : REQ004;
    requirement req005 : REQ005;
    requirement req006 : REQ006;
    requirement req007 : REQ007;
    requirement req008 : REQ008;
    requirement req009 : REQ009;
    requirement req010 : REQ010;
    requirement req011 : REQ011;

    verification def VerificarREQ001 { verify req001; }
    verification def VerificarREQ002 { verify req002; }
    verification def VerificarREQ003 { verify req003; }
    verification def VerificarREQ004 { verify req004; }
    verification def VerificarREQ005 { verify req005; }
    verification def VerificarREQ006 { verify req006; }
    verification def VerificarREQ007 { verify req007; }
    verification def VerificarREQ008 { verify req008; }
    verification def VerificarREQ009 { verify req009; }
    verification def VerificarREQ010 { verify req010; }
}
```

```python
import os
import threading
import time

import paho.mqtt.client as mqtt
import pytest


HOST = os.environ.get("MQTT_HOST", "localhost")
PUERTO = int(os.environ.get("MQTT_PUERTO", "1883"))
CONTRASENA = os.environ.get(
    "MQTT_PRUEBAS_CONTRASENA", "pruebas-prueba-local"
)
TOPIC_SET = "cerradura/set"
TOPIC_STATE = "cerradura/state"
TOPIC_AVAILABILITY = "cerradura/availability"
TOPIC_CONTROL = "sim/cerradura/control"


class Probe:
    """Cliente de pruebas que registra los mensajes recibidos."""

    def __init__(self):
        self._condition = threading.Condition()
        self._messages = []
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.username_pw_set("pruebas", CONTRASENA)
        self.client.on_message = self._on_message
        self.client.connect(HOST, PUERTO)
        self.client.loop_start()

    def _on_message(self, _client, _userdata, message):
        with self._condition:
            seq = len(self._messages)
            self._messages.append(
                (
                    seq,
                    message.topic,
                    message.payload.decode(),
                    message.retain,
                    time.monotonic(),
                )
            )
            self._condition.notify_all()

    def subscribe(self, topic):
        with self._condition:
            start = len(self._messages)
        self.client.subscribe(topic)
        return self.wait_for(lambda m: m[1] == topic, timeout=3.0, start=start)

    def publish(self, topic, payload, retain=False):
        self.client.publish(topic, payload, retain=retain)

    def count(self):
        with self._condition:
            return len(self._messages)

    def wait_for(self, predicate, timeout, start=0):
        deadline = time.monotonic() + timeout
        with self._condition:
            while True:
                for message in self._messages[start:]:
                    if predicate(message):
                        return message
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise AssertionError("no llegó el mensaje esperado a tiempo")
                self._condition.wait(remaining)

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()


def _subscribe_state():
    probe = Probe()
    retained = probe.subscribe(TOPIC_STATE)
    return probe, retained


def _subscribe_availability():
    probe = Probe()
    retained = probe.subscribe(TOPIC_AVAILABILITY)
    return probe, retained


def _command(probe, action, code="1234"):
    probe.publish(TOPIC_SET, f'{{"action":"{action}","code":"{code}"}}')


def _set_and_wait(probe, action, expected):
    start = probe.count()
    _command(probe, action)
    return probe.wait_for(
        lambda m: m[1] == TOPIC_STATE and m[2] == expected,
        timeout=3.0,
        start=start,
    )


@pytest.mark.verifica("REQ-001")
def test_lock_publica_locked_en_menos_de_3_segundos():
    probe, _ = _subscribe_state()
    try:
        _set_and_wait(probe, "UNLOCK", "UNLOCKED")
        start = probe.count()
        publicado = time.monotonic()
        _command(probe, "LOCK")
        final = probe.wait_for(
            lambda m: m[1] == TOPIC_STATE and m[2] == "LOCKED",
            timeout=2.95,
            start=start,
        )
        assert final[4] - publicado < 3.0
    finally:
        probe.close()


@pytest.mark.verifica("REQ-002")
def test_unlock_publica_unlocked_en_menos_de_3_segundos():
    probe, _ = _subscribe_state()
    try:
        _set_and_wait(probe, "LOCK", "LOCKED")
        start = probe.count()
        publicado = time.monotonic()
        _command(probe, "UNLOCK")
        final = probe.wait_for(
            lambda m: m[1] == TOPIC_STATE and m[2] == "UNLOCKED",
            timeout=2.95,
            start=start,
        )
        assert final[4] - publicado < 3.0
    finally:
        probe.close()


@pytest.mark.verifica("REQ-003")
def test_publica_estado_intermedio_antes_del_final_en_ambos_sentidos():
    probe, _ = _subscribe_state()
    try:
        for action, intermediate, final in (
            ("UNLOCK", "UNLOCKING", "UNLOCKED"),
            ("LOCK", "LOCKING", "LOCKED"),
        ):
            start = probe.count()
            _command(probe, action)
            moving = probe.wait_for(
                lambda m: m[1] == TOPIC_STATE and m[2] == intermediate,
                timeout=3.0,
                start=start,
            )
            done = probe.wait_for(
                lambda m: m[1] == TOPIC_STATE and m[2] == final,
                timeout=3.0,
                start=moving[0] + 1,
            )
            assert moving[0] < done[0]
            assert moving[4] < done[4]
    finally:
        probe.close()


@pytest.mark.verifica("REQ-004")
def test_estado_se_entrega_retenido_a_un_suscriptor_tardio():
    probe, _ = _subscribe_state()
    tardio = None
    try:
        _set_and_wait(probe, "LOCK", "LOCKED")
        tardio = Probe()
        retained = tardio.subscribe(TOPIC_STATE)
        assert retained[2] == "LOCKED"
        assert retained[3] is True
    finally:
        probe.close()
        if tardio is not None:
            tardio.close()


@pytest.mark.verifica("REQ-005")
def test_al_reconectar_publica_online_retenido():
    probe, inicial = _subscribe_availability()
    tardio = None
    try:
        assert inicial[2] == "online"
        start = probe.count()
        probe.publish(TOPIC_CONTROL, "desconectar")

        offline = probe.wait_for(
            lambda m: m[1] == TOPIC_AVAILABILITY and m[2] == "offline",
            timeout=3.0,
            start=start,
        )
        online = probe.wait_for(
            lambda m: m[1] == TOPIC_AVAILABILITY and m[2] == "online",
            timeout=5.0,
            start=offline[0] + 1,
        )

        tardio = Probe()
        retained = tardio.subscribe(TOPIC_AVAILABILITY)
        assert retained[2] == "online"
        assert retained[3] is True
        assert online[0] > offline[0]
    finally:
        probe.close()
        if tardio is not None:
            tardio.close()


@pytest.mark.verifica("REQ-006")
def test_desconexion_inesperada_publica_offline_retenido():
    probe, inicial = _subscribe_availability()
    tardio = None
    try:
        assert inicial[2] == "online"
        start = probe.count()
        probe.publish(TOPIC_CONTROL, "desconectar")

        offline = probe.wait_for(
            lambda m: m[1] == TOPIC_AVAILABILITY and m[2] == "offline",
            timeout=3.0,
            start=start,
        )
        tardio = Probe()
        retained = tardio.subscribe(TOPIC_AVAILABILITY)
        assert retained[2] == "offline"
        assert retained[3] is True
        assert offline[2] == "offline"
    finally:
        probe.close()
        if tardio is not None:
            tardio.close()


@pytest.mark.verifica("REQ-007")
def test_ignora_accion_distinta_de_lock_y_unlock():
    probe, retained_before = _subscribe_state()
    tardio = None
    try:
        start = probe.count()
        probe.publish(
            TOPIC_SET, '{"action":"JIMMY","code":"1234"}'
        )
        time.sleep(0.8)
        assert probe.count() == start, "se publicó un estado ante una acción inválida"

        tardio = Probe()
        retained_after = tardio.subscribe(TOPIC_STATE)
        assert retained_after[2] == retained_before[2]
        assert retained_after[3] is True
    finally:
        probe.close()
        if tardio is not None:
            tardio.close()


@pytest.mark.verifica("REQ-008")
def test_ignora_orden_sin_codigo_o_con_codigo_incorrecto():
    probe, retained_before = _subscribe_state()
    tardio = None
    try:
        start = probe.count()
        probe.publish(TOPIC_SET, '{"action":"UNLOCK"}')
        time.sleep(0.8)
        assert probe.count() == start, "se publicó un estado sin código"

        start = probe.count()
        probe.publish(
            TOPIC_SET, '{"action":"UNLOCK","code":"9999"}'
        )
        time.sleep(0.8)
        assert probe.count() == start, "se publicó un estado con código incorrecto"

        tardio = Probe()
        retained_after = tardio.subscribe(TOPIC_STATE)
        assert retained_after[2] == retained_before[2]
        assert retained_after[3] is True
    finally:
        probe.close()
        if tardio is not None:
            tardio.close()


@pytest.mark.verifica("REQ-009")
def test_el_broker_rechaza_conexiones_sin_credenciales():
    conectado = threading.Event()
    resultado = {}

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    def al_conectar(_client, _userdata, _flags, reason_code, _properties):
        resultado["reason_code"] = reason_code
        conectado.set()

    cliente.on_connect = al_conectar
    cliente.connect(HOST, PUERTO)
    cliente.loop_start()
    try:
        assert conectado.wait(3.0), "no se recibió respuesta de conexión"
        assert resultado["reason_code"].is_failure, (
            "el bróker aceptó una conexión sin credenciales"
        )
    finally:
        cliente.disconnect()
        cliente.loop_stop()


@pytest.mark.verifica("REQ-010")
def test_pruebas_no_puede_publicar_en_state_ni_availability():
    probe = Probe()
    try:
        probe.subscribe(TOPIC_STATE)
        probe.subscribe(TOPIC_AVAILABILITY)
        start = probe.count()

        probe.publish(TOPIC_STATE, "UNLOCKED")
        probe.publish(TOPIC_AVAILABILITY, "offline")
        time.sleep(0.8)

        recibidos = probe._messages[start:]
        assert not any(
            m[1] in (TOPIC_STATE, TOPIC_AVAILABILITY) for m in recibidos
        ), "el bróker permitió una publicación no autorizada"
    finally:
        probe.close()
```
