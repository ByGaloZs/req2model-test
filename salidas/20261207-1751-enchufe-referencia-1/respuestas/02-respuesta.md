No se pueden verificar por MQTT los requisitos **REQ-004, REQ-015, REQ-016, REQ-017, REQ-019 y REQ-021**: requieren comprobar actualizaciones, comportamiento ante un corte eléctrico, provisión de credenciales, resistencia a fuerza bruta, cifrado con una configuración TLS conocida e interfaces expuestas, respectivamente. Para **REQ-020**, la prueba comprueba que un cliente anónimo no puede conectarse y, por tanto, tampoco cambiar la configuración; no demuestra por sí sola que todos los cambios estén restringidos a clientes autenticados.

```sysml
package EnchufeInteligente {
    part def Rele;
    part def ClienteMQTT;
    part def BrokerMQTT;

    part def EnchufeInteligente {
        part rele : Rele;
        part clienteMQTT : ClienteMQTT;
    }

    requirement def <'REQ-001'> EncenderPorMQTT {
        doc /* ON en cmnd/enchufe/POWER enciende el relé y confirma ON en stat/enchufe/POWER en menos de 1 s. */
    }

    requirement def <'REQ-002'> TelemetriaPeriodica {
        doc /* Publica tele/enchufe/STATE con el periodo TelePeriod e incluye POWER con valor ON u OFF. */
    }

    requirement def <'REQ-003'> RechazarClientesAnonimos {
        doc /* El bróker rechaza conexiones de clientes sin autenticación. */
    }

    requirement def <'REQ-004'> ActualizacionSegura {
        doc /* El software del enchufe se puede actualizar de forma segura. */
    }

    requirement def <'REQ-005'> ApagarPorMQTT {
        doc /* OFF en cmnd/enchufe/POWER apaga el relé y confirma OFF en stat/enchufe/POWER. */
    }

    requirement def <'REQ-006'> AlternarPorMQTT {
        doc /* TOGGLE cambia el relé al estado contrario y confirma el estado resultante. */
    }

    requirement def <'REQ-007'> AceptarValoresNumericos {
        doc /* Acepta 1 y 0 como equivalentes a ON y OFF. */
    }

    requirement def <'REQ-008'> PublicarResultadoDePotencia {
        doc /* Tras una orden de potencia, publica en stat/enchufe/RESULT un JSON con POWER igual al estado resultante. */
    }

    requirement def <'REQ-009'> ConsultarEstado {
        doc /* Una carga vacía en cmnd/enchufe/POWER publica el estado actual sin cambiarlo. */
    }

    requirement def <'REQ-010'> ConfigurarTelePeriod {
        doc /* Acepta un entero entre 10 y 3600 y confirma el valor en stat/enchufe/RESULT. */
    }

    requirement def <'REQ-011'> CamposDeTiempoEnTelemetria {
        doc /* Cada mensaje STATE incluye Time en ISO 8601, Uptime y UptimeSec. */
    }

    requirement def <'REQ-012'> LWTOnlineRetenido {
        doc /* Al conectarse, publica Online retenido en tele/enchufe/LWT. */
    }

    requirement def <'REQ-013'> LWTOffline {
        doc /* Si pierde la conexión sin DISCONNECT, el bróker publica Offline en tele/enchufe/LWT. */
    }

    requirement def <'REQ-014'> PotenciaNoRetenida {
        doc /* stat/enchufe/POWER no se publica como mensaje retenido. */
    }

    requirement def <'REQ-015'> RecuperarEstadoTrasCorte {
        doc /* Tras un corte de alimentación, recupera el último estado guardado del relé. */
    }

    requirement def <'REQ-016'> SinContrasenaUniversal {
        doc /* Cada enchufe tiene una contraseña única o definida por el usuario, no una contraseña común por defecto. */
    }

    requirement def <'REQ-017'> MitigarFuerzaBruta {
        doc /* Hace impracticables los ataques de fuerza bruta contra la autenticación de red. */
    }

    requirement def <'REQ-018'> ACLDeTemasDeSalida {
        doc /* Ningún cliente distinto del enchufe puede publicar en stat/enchufe/# ni tele/enchufe/#. */
    }

    requirement def <'REQ-019'> ComunicacionesCifradas {
        doc /* Cifra las comunicaciones con criptografía de buenas prácticas. */
    }

    requirement def <'REQ-020'> ConfiguracionAutenticada {
        doc /* Solo clientes autenticados pueden cambiar la configuración del enchufe. */
    }

    requirement def <'REQ-021'> MinimizarInterfaces {
        doc /* Mantiene deshabilitadas las interfaces de red y lógicas que no utiliza. */
    }

    verification def <'VER-001'> VerificarEncendido {
        subject sut : EnchufeInteligente;
        objective { verify requirement EncenderPorMQTT; }
    }

    verification def <'VER-002'> VerificarTelemetriaPeriodica {
        subject sut : EnchufeInteligente;
        objective { verify requirement TelemetriaPeriodica; }
    }

    verification def <'VER-003'> VerificarRechazoAnonimo {
        subject sut : EnchufeInteligente;
        objective { verify requirement RechazarClientesAnonimos; }
    }

    verification def <'VER-005'> VerificarApagado {
        subject sut : EnchufeInteligente;
        objective { verify requirement ApagarPorMQTT; }
    }

    verification def <'VER-006'> VerificarToggle {
        subject sut : EnchufeInteligente;
        objective { verify requirement AlternarPorMQTT; }
    }

    verification def <'VER-007'> VerificarValoresNumericos {
        subject sut : EnchufeInteligente;
        objective { verify requirement AceptarValoresNumericos; }
    }

    verification def <'VER-008'> VerificarResultadoPotencia {
        subject sut : EnchufeInteligente;
        objective { verify requirement PublicarResultadoDePotencia; }
    }

    verification def <'VER-009'> VerificarConsulta {
        subject sut : EnchufeInteligente;
        objective { verify requirement ConsultarEstado; }
    }

    verification def <'VER-010'> VerificarTelePeriod {
        subject sut : EnchufeInteligente;
        objective { verify requirement ConfigurarTelePeriod; }
    }

    verification def <'VER-011'> VerificarCamposDeTiempo {
        subject sut : EnchufeInteligente;
        objective { verify requirement CamposDeTiempoEnTelemetria; }
    }

    verification def <'VER-012'> VerificarLWTOnline {
        subject sut : EnchufeInteligente;
        objective { verify requirement LWTOnlineRetenido; }
    }

    verification def <'VER-013'> VerificarLWTOffline {
        subject sut : EnchufeInteligente;
        objective { verify requirement LWTOffline; }
    }

    verification def <'VER-014'> VerificarPotenciaNoRetenida {
        subject sut : EnchufeInteligente;
        objective { verify requirement PotenciaNoRetenida; }
    }

    verification def <'VER-018'> VerificarACL {
        subject sut : EnchufeInteligente;
        objective { verify requirement ACLDeTemasDeSalida; }
    }

    verification def <'VER-020'> VerificarAccesoAutenticado {
        subject sut : EnchufeInteligente;
        objective { verify requirement ConfiguracionAutenticada; }
    }
}
```

```python
import json
import os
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


class Capturador:
    def __init__(self):
        self.mensajes = []
        self.cv = threading.Condition()

    def al_recibir(self, _cliente, _usuario, mensaje):
        registro = {
            "tema": mensaje.topic,
            "payload": mensaje.payload.decode("utf-8"),
            "retain": mensaje.retain,
            "instante": time.monotonic(),
        }
        with self.cv:
            self.mensajes.append(registro)
            self.cv.notify_all()

    def cantidad(self):
        with self.cv:
            return len(self.mensajes)

    def esperar(self, predicado, timeout, desde=0):
        limite = time.monotonic() + timeout
        with self.cv:
            while True:
                for mensaje in self.mensajes[desde:]:
                    if predicado(mensaje):
                        return mensaje
                restante = limite - time.monotonic()
                if restante <= 0:
                    raise AssertionError("no llegó el mensaje esperado")
                self.cv.wait(restante)

    def esperar_cantidad(self, cantidad, timeout, desde=0):
        limite = time.monotonic() + timeout
        with self.cv:
            while True:
                encontrados = self.mensajes[desde:]
                if len(encontrados) >= cantidad:
                    return encontrados
                restante = limite - time.monotonic()
                if restante <= 0:
                    raise AssertionError(
                        f"solo llegaron {len(encontrados)} de {cantidad} mensajes"
                    )
                self.cv.wait(restante)

    def copia(self):
        with self.cv:
            return list(self.mensajes)


@pytest.fixture
def cliente():
    conectado = threading.Event()
    resultado = {}

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.username_pw_set("pruebas", CONTRASENA)

    def al_conectar(_c, _u, _flags, razon, _propiedades):
        resultado["fallo"] = razon.is_failure
        conectado.set()

    c.on_connect = al_conectar
    c.connect(HOST, PUERTO)
    c.loop_start()
    try:
        assert conectado.wait(5), "no llegó el CONNACK del bróker"
        assert not resultado["fallo"], "el bróker rechazó al usuario pruebas"
        yield c
    finally:
        c.disconnect()
        c.loop_stop()


def suscribir(cliente, *temas):
    confirmado = threading.Event()
    resultado = {}

    def al_suscribir(_c, _u, _mid, codigos, _propiedades):
        resultado["fallo"] = any(codigo.is_failure for codigo in codigos)
        confirmado.set()

    cliente.on_subscribe = al_suscribir
    rc, _mid = cliente.subscribe([(tema, 0) for tema in temas])
    assert rc == mqtt.MQTT_ERR_SUCCESS
    assert confirmado.wait(5), "no llegó el SUBACK"
    assert not resultado["fallo"], f"el bróker rechazó la suscripción a {temas}"


def escuchar(cliente, *temas):
    capturador = Capturador()
    cliente.on_message = capturador.al_recibir
    suscribir(cliente, *temas)
    return capturador


def enviar(cliente, tema, carga, qos=0):
    info = cliente.publish(tema, payload=carga, qos=qos)
    assert info.rc == mqtt.MQTT_ERR_SUCCESS


def esperar_estado(capturador, estado, timeout=2, desde=0):
    return capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/POWER"
        and m["payload"] == estado
        and not m["retain"],
        timeout,
        desde,
    )


def consultar_estado(cliente, capturador):
    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", b"")
    return esperar_estado(capturador, "ON", 2, desde) if False else capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/POWER"
        and m["payload"] in ("ON", "OFF")
        and not m["retain"],
        2,
        desde,
    )["payload"]


def establecer_periodo(cliente, capturador, periodo):
    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/TelePeriod", str(periodo))
    mensaje = capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/RESULT"
        and _json_valor(m["payload"], "TelePeriod") == periodo,
        3,
        desde,
    )
    return mensaje


def _json_valor(payload, campo):
    try:
        return json.loads(payload).get(campo)
    except (ValueError, AttributeError):
        return None


@pytest.mark.verifica("REQ-001")
def test_enciende_y_confirma_en_menos_de_un_segundo(cliente):
    capturador = escuchar(
        cliente, "stat/enchufe/POWER", "stat/enchufe/RESULT"
    )
    desde = capturador.cantidad()
    inicio = time.monotonic()
    enviar(cliente, "cmnd/enchufe/POWER", "ON")

    estado = capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/POWER"
        and m["payload"] == "ON"
        and not m["retain"],
        1.0,
        desde,
    )
    resultado = capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/RESULT"
        and _json_valor(m["payload"], "POWER") == "ON",
        2.0,
        desde,
    )
    assert estado["instante"] - inicio < 1.0
    assert _json_valor(resultado["payload"], "POWER") == "ON"


@pytest.mark.verifica("REQ-002")
def test_publica_telemetria_con_el_periodo_configurado(cliente):
    capturador = escuchar(
        cliente, "stat/enchufe/RESULT", "tele/enchufe/STATE"
    )
    establecer_periodo(cliente, capturador, 10)

    desde = capturador.cantidad()
    estados = [
        m for m in capturador.esperar_cantidad(2, 25, desde)
        if m["tema"] == "tele/enchufe/STATE"
    ]
    assert len(estados) >= 2
    intervalos = [
        estados[i + 1]["instante"] - estados[i]["instante"]
        for i in range(len(estados) - 1)
    ]
    assert any(7 <= intervalo <= 14 for intervalo in intervalos)

    for mensaje in estados[:2]:
        datos = json.loads(mensaje["payload"])
        assert datos["POWER"] in ("ON", "OFF")


@pytest.mark.verifica("REQ-003")
@pytest.mark.verifica("REQ-020")
def test_cliente_anonimo_no_puede_conectarse(cliente):
    # La fixture autenticada confirma que el bróker está accesible.
    anonimo = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    respuesta = {}
    recibido = threading.Event()

    def al_conectar(_c, _u, _flags, razon, _propiedades):
        respuesta["fallo"] = razon.is_failure
        recibido.set()

    anonimo.on_connect = al_conectar
    anonimo.connect(HOST, PUERTO)
    anonimo.loop_start()
    try:
        assert recibido.wait(5), "no llegó respuesta a la conexión anónima"
        assert respuesta["fallo"], "el bróker aceptó una conexión anónima"
    finally:
        anonimo.disconnect()
        anonimo.loop_stop()


@pytest.mark.verifica("REQ-005")
def test_apaga_y_confirma_off(cliente):
    capturador = escuchar(
        cliente, "stat/enchufe/POWER", "stat/enchufe/RESULT"
    )
    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", "OFF")

    estado = esperar_estado(capturador, "OFF", 2, desde)
    resultado = capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/RESULT"
        and _json_valor(m["payload"], "POWER") == "OFF",
        2,
        desde,
    )
    assert estado["payload"] == "OFF"
    assert _json_valor(resultado["payload"], "POWER") == "OFF"


@pytest.mark.verifica("REQ-006")
def test_toggle_cambia_al_estado_contrario(cliente):
    capturador = escuchar(cliente, "stat/enchufe/POWER")
    estado_inicial = consultar_estado(cliente, capturador)
    esperado = "OFF" if estado_inicial == "ON" else "ON"

    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", "TOGGLE")
    estado = esperar_estado(capturador, esperado, 2, desde)
    assert estado["payload"] == esperado


@pytest.mark.verifica("REQ-007")
def test_acepta_1_y_0_como_on_y_off(cliente):
    capturador = escuchar(cliente, "stat/enchufe/POWER")

    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", "1")
    assert esperar_estado(capturador, "ON", 2, desde)["payload"] == "ON"

    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", "0")
    assert esperar_estado(capturador, "OFF", 2, desde)["payload"] == "OFF"


@pytest.mark.verifica("REQ-008")
def test_publica_resultado_json_tras_orden_de_potencia(cliente):
    capturador = escuchar(cliente, "stat/enchufe/RESULT")
    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", "ON")

    resultado = capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/RESULT"
        and _json_valor(m["payload"], "POWER") == "ON",
        2,
        desde,
    )
    assert json.loads(resultado["payload"])["POWER"] == "ON"


@pytest.mark.verifica("REQ-009")
def test_carga_vacia_consulta_sin_cambiar_el_estado(cliente):
    capturador = escuchar(cliente, "stat/enchufe/POWER")
    estado_inicial = consultar_estado(cliente, capturador)

    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", b"")
    respuesta = capturador.esperar(
        lambda m: m["tema"] == "stat/enchufe/POWER"
        and m["payload"] in ("ON", "OFF")
        and not m["retain"],
        2,
        desde,
    )
    assert respuesta["payload"] == estado_inicial


@pytest.mark.verifica("REQ-010")
def test_configura_y_confirma_teleperiod(cliente):
    capturador = escuchar(cliente, "stat/enchufe/RESULT")
    respuesta = establecer_periodo(cliente, capturador, 30)
    assert json.loads(respuesta["payload"])["TelePeriod"] == 30
    establecer_periodo(cliente, capturador, 10)


@pytest.mark.verifica("REQ-011")
def test_telemetria_incluye_hora_y_tiempos_de_marcha(cliente):
    capturador = escuchar(
        cliente, "stat/enchufe/RESULT", "tele/enchufe/STATE"
    )
    establecer_periodo(cliente, capturador, 10)

    desde = capturador.cantidad()
    mensaje = capturador.esperar(
        lambda m: m["tema"] == "tele/enchufe/STATE",
        15,
        desde,
    )
    datos = json.loads(mensaje["payload"])

    hora = datetime.fromisoformat(datos["Time"].replace("Z", "+00:00"))
    assert hora is not None
    assert isinstance(datos["Uptime"], str)
    assert re.fullmatch(r"\d+T\d{2}:\d{2}:\d{2}", datos["Uptime"])

    dias, reloj = datos["Uptime"].split("T")
    horas, minutos, segundos = map(int, reloj.split(":"))
    uptime_calculado = (
        int(dias) * 86400 + horas * 3600 + minutos * 60 + segundos
    )
    assert isinstance(datos["UptimeSec"], int)
    assert datos["UptimeSec"] == uptime_calculado


@pytest.mark.verifica("REQ-012")
def test_lwt_online_es_retenido(cliente):
    capturador = escuchar(cliente, "tele/enchufe/LWT")
    online = capturador.esperar(
        lambda m: m["tema"] == "tele/enchufe/LWT"
        and m["payload"] == "Online",
        5,
    )
    assert online["retain"], "Online no llegó como mensaje retenido"


@pytest.mark.verifica("REQ-013")
def test_lwt_publica_offline_ante_desconexion_inesperada(cliente):
    capturador = escuchar(cliente, "tele/enchufe/LWT")
    capturador.esperar(
        lambda m: m["tema"] == "tele/enchufe/LWT"
        and m["payload"] == "Online",
        5,
    )

    desde = capturador.cantidad()
    enviar(cliente, "sim/enchufe/control", "desconectar")
    offline = capturador.esperar(
        lambda m: m["tema"] == "tele/enchufe/LWT"
        and m["payload"] == "Offline",
        8,
        desde,
    )
    assert offline["payload"] == "Offline"


@pytest.mark.verifica("REQ-014")
def test_power_no_se_publica_retenido(cliente):
    capturador = escuchar(cliente, "stat/enchufe/POWER")
    time.sleep(0.3)

    assert not any(
        m["tema"] == "stat/enchufe/POWER" and m["retain"]
        for m in capturador.copia()
    ), "había un mensaje retenido en stat/enchufe/POWER"

    desde = capturador.cantidad()
    enviar(cliente, "cmnd/enchufe/POWER", "ON")
    mensaje = esperar_estado(capturador, "ON", 2, desde)
    assert not mensaje["retain"]


@pytest.mark.verifica("REQ-018")
def test_cliente_pruebas_no_puede_publicar_en_temas_de_salida(cliente):
    capturador = escuchar(
        cliente, "stat/enchufe/RESULT", "tele/enchufe/STATE"
    )
    marcador = "publicacion-no-autorizada-" + str(time.monotonic_ns())

    desde = capturador.cantidad()
    enviar(cliente, "stat/enchufe/RESULT", marcador)
    enviar(cliente, "tele/enchufe/STATE", marcador)
    time.sleep(1)

    recibidos = capturador.copia()[desde:]
    assert not any(m["payload"] == marcador for m in recibidos), (
        "el bróker permitió al usuario pruebas publicar en temas de salida"
    )
```

