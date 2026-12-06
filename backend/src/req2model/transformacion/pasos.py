"""Biblioteca de pasos MQTT y cliente de pruebas. **Sin IA.**"""

from __future__ import annotations

import json
import os
import queue
import re
import threading
import time
import uuid
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from typing import Any, Protocol

import paho.mqtt.client as mqtt

DEFAULT_HOST = "localhost"
DEFAULT_PUERTO = 1883
DEFAULT_CONTRASENA_PRUEBAS = "pruebas-prueba-local"
_PLAZO_CONEXION_S = 5.0


class ClienteMQTT(Protocol):
    """Interfaz mínima de un cliente MQTT para ejecutar los pasos."""

    def conectar(self, usuario: str | None = None, contrasena: str | None = None) -> bool:
        """Conecta al bróker; devuelve ``True`` si el CONNACK acepta la sesión."""

    def desconectar(self) -> None:
        """Cierra la conexión con el bróker."""

    def suscribir(self, tema: str) -> None:
        """Se suscribe a ``tema``; lanza ``PermissionError`` si el bróker deniega la suscripción."""

    def publicar(self, tema: str, mensaje: str, retenido: bool = False) -> bool:
        """Publica en ``tema``; devuelve ``True`` si el bróker acepta la publicación."""

    def al_recibir(self, callback: Callable[[str, str, bool, float], None]) -> None:
        """Registra un manejador ``(tema, carga, retenido, marca_tiempo)``."""


class ClientePahoMQTT:
    """Adaptador sobre ``paho-mqtt`` con MQTT v5 y QoS 1."""

    def __init__(self, host: str | None = None, puerto: int | None = None) -> None:
        self.host = host or os.environ.get("MQTT_HOST", DEFAULT_HOST)
        self.puerto = puerto if puerto is not None else int(os.environ.get("MQTT_PUERTO", str(DEFAULT_PUERTO)))
        self._callback: Callable[[str, str, bool, float], None] | None = None
        self._cliente: mqtt.Client | None = None
        self._lock = threading.Lock()
        self._publicaciones: dict[int, tuple[threading.Event, dict[str, bool]]] = {}

    def al_recibir(self, callback: Callable[[str, str, bool, float], None]) -> None:
        self._callback = callback

    def conectar(self, usuario: str | None = None, contrasena: str | None = None) -> bool:
        cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"req2model-pruebas-{uuid.uuid4().hex[:8]}",
            protocol=mqtt.MQTTv5,
        )
        if usuario is not None:
            cliente.username_pw_set(usuario, contrasena)

        conectado = threading.Event()
        resultado: dict[str, bool] = {}

        def _on_connect(_c, _u, _f, codigo, _p) -> None:
            resultado["ok"] = not codigo.is_failure
            conectado.set()

        def _on_message(_c, _u, mensaje: mqtt.MQTTMessage) -> None:
            if self._callback is not None:
                carga = mensaje.payload.decode("utf-8", errors="replace")
                self._callback(mensaje.topic, carga, bool(mensaje.retain), time.monotonic())

        def _on_publish(_c, _u, mid: int, codigo_pub, _p) -> None:
            with self._lock:
                entrada = self._publicaciones.setdefault(mid, (threading.Event(), {}))
                entrada[1]["ok"] = not codigo_pub.is_failure
                entrada[0].set()

        cliente.on_connect = _on_connect
        cliente.on_message = _on_message
        cliente.on_publish = _on_publish
        cliente.connect(self.host, self.puerto)
        cliente.loop_start()
        if not conectado.wait(_PLAZO_CONEXION_S):
            cliente.loop_stop()
            raise TimeoutError(f"El bróker MQTT ({self.host}:{self.puerto}) no respondió al CONNECT.")
        self._cliente = cliente
        if not resultado.get("ok", False):
            self.desconectar()
            return False
        return True

    def desconectar(self) -> None:
        if self._cliente is not None:
            self._cliente.disconnect()
            self._cliente.loop_stop()
            self._cliente = None

    def suscribir(self, tema: str) -> None:
        if self._cliente is None:
            raise RuntimeError("Cliente MQTT no conectado")
        suscrito = threading.Event()
        codigos: list[Any] = []

        def _on_subscribe(_c, _u, _mid, lista_codigos, _p) -> None:
            codigos.extend(lista_codigos)
            suscrito.set()

        self._cliente.on_subscribe = _on_subscribe
        self._cliente.subscribe(tema, qos=1)
        if not suscrito.wait(_PLAZO_CONEXION_S):
            raise TimeoutError(f"El bróker no confirmó la suscripción a {tema!r}.")
        # El SUBACK llega aunque la ACL deniegue la lectura: hay que mirar su código de razón.
        if any(codigo.is_failure for codigo in codigos):
            raise PermissionError(f"El bróker denegó la suscripción a {tema!r}: {codigos}.")

    def publicar(self, tema: str, mensaje: str, retenido: bool = False) -> bool:
        if self._cliente is None:
            raise RuntimeError("Cliente MQTT no conectado")
        info = self._cliente.publish(tema, mensaje, qos=1, retain=retenido)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            return False
        with self._lock:
            evento, estado = self._publicaciones.setdefault(info.mid, (threading.Event(), {}))
        if not evento.wait(_PLAZO_CONEXION_S):
            raise TimeoutError(f"El bróker no confirmó la publicación en {tema!r}.")
        with self._lock:
            self._publicaciones.pop(info.mid, None)
        return estado.get("ok", False)


FabricaCliente = Callable[[], ClienteMQTT]
_fabrica_por_defecto: FabricaCliente = ClientePahoMQTT


@contextmanager
def usar_fabrica_cliente(fabrica: FabricaCliente):
    """Sustituye temporalmente la fábrica de clientes MQTT (útil en pruebas unitarias)."""
    global _fabrica_por_defecto
    anterior = _fabrica_por_defecto
    _fabrica_por_defecto = fabrica
    try:
        yield
    finally:
        _fabrica_por_defecto = anterior


class SesionPasos:
    """Estado compartido durante una verificación (suscripciones, colas y últimos mensajes)."""

    def __init__(
        self,
        cliente: ClienteMQTT,
        fabrica_cliente: FabricaCliente,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self.cliente = cliente
        self.fabrica_cliente = fabrica_cliente
        self.reloj = reloj
        self._colas: dict[str, queue.Queue[tuple[float, str, bool]]] = {}
        self._suscritos: set[str] = set()
        self._lock = threading.Lock()
        self.ultimos_mensajes: dict[str, str] = {}
        # True mientras los pasos ejecutados desde el último vaciado son todos publicaciones.
        self.en_serie_de_publicaciones = False
        self.cliente.al_recibir(self._al_recibir)

    def _cola(self, tema: str) -> queue.Queue[tuple[float, str, bool]]:
        with self._lock:
            if tema not in self._colas:
                self._colas[tema] = queue.Queue()
            return self._colas[tema]

    def _al_recibir(self, tema: str, carga: str, retenido: bool, marca_tiempo: float) -> None:
        self._cola(tema).put((marca_tiempo, carga, retenido))

    def asegurar_suscripcion(self, tema: str) -> None:
        if tema not in self._suscritos:
            self._cola(tema)
            self.cliente.suscribir(tema)
            self._suscritos.add(tema)

    def esperar_en_cola(self, tema: str, timeout_s: float) -> tuple[float, str, bool] | None:
        try:
            return self._cola(tema).get(timeout=max(0.0, timeout_s))
        except queue.Empty:
            return None

    def vaciar_cola(self, tema: str) -> None:
        cola = self._cola(tema)
        while True:
            try:
                cola.get_nowait()
            except queue.Empty:
                break

    def empezar_paso(self) -> None:
        """Marca el inicio de un paso que no publica: cierra la serie de publicaciones en curso."""
        self.en_serie_de_publicaciones = False

    def preparar_publicacion(self) -> None:
        """Al empezar una serie de publicaciones, descarta los mensajes pendientes.

        Lo que llegó antes de la serie no es respuesta a ella; lo que llega entre dos
        publicaciones seguidas sí puede serlo (de la primera) y se conserva.
        """
        if not self.en_serie_de_publicaciones:
            self.vaciar_colas()
            self.en_serie_de_publicaciones = True

    def vaciar_colas(self) -> None:
        """Descarta los mensajes pendientes de todos los temas suscritos."""
        with self._lock:
            temas = list(self._colas)
        for tema in temas:
            self.vaciar_cola(tema)


@contextmanager
def abrir_sesion(
    temas_salida: Iterable[str] = (),
    fabrica_cliente: FabricaCliente | None = None,
    reloj: Callable[[], float] = time.monotonic,
):
    """Abre una sesión MQTT como usuario ``pruebas`` y pre-suscribe los temas de salida."""
    fabrica = fabrica_cliente or _fabrica_por_defecto
    cliente = fabrica()
    contrasena = os.environ.get("MQTT_PRUEBAS_CONTRASENA", DEFAULT_CONTRASENA_PRUEBAS)
    if not cliente.conectar("pruebas", contrasena):
        raise AssertionError("El bróker rechazó las credenciales del usuario 'pruebas'.")
    sesion = SesionPasos(cliente, fabrica, reloj=reloj)
    try:
        for tema in temas_salida:
            sesion.asegurar_suscripcion(tema)
        yield sesion
    finally:
        cliente.desconectar()


# --- Implementación de los pasos del vocabulario cerrado ---------------------


def publicar(sesion: SesionPasos, tema: str, mensaje: str, retenido: bool = False) -> None:
    """Publica ``mensaje`` en ``tema`` y falla si el bróker lo deniega.

    Si es la primera publicación de una serie seguida, antes descarta los mensajes pendientes:
    lo que llegó antes no puede ser su respuesta, y un ``esperar_mensaje`` posterior lo tomaría
    por ella (por ejemplo, el ``stat/.../RESULT`` que sobra de un ``estado_previo``). Entre
    publicaciones seguidas no se vacía, para no perder la respuesta a la primera.
    """
    sesion.preparar_publicacion()
    aceptada = sesion.cliente.publicar(tema, mensaje, retenido=retenido)
    assert aceptada, f"El bróker denegó publicar en {tema!r}."


def esperar_mensaje(
    sesion: SesionPasos,
    tema: str,
    mensaje: str | None = None,
    plazo_ms: int = 1000,
) -> str:
    """Espera un mensaje en ``tema`` dentro de ``plazo_ms``; si ``mensaje`` se indica, exige coincidencia."""
    sesion.empezar_paso()
    sesion.asegurar_suscripcion(tema)
    limite = sesion.reloj() + plazo_ms / 1000.0
    ultimo_distinto: str | None = None

    while True:
        restante = limite - sesion.reloj()
        if restante <= 0:
            break
        recibido = sesion.esperar_en_cola(tema, restante)
        if recibido is None:
            break
        _, carga, _ = recibido
        if mensaje is None or carga == mensaje:
            sesion.ultimos_mensajes[tema] = carga
            return carga
        ultimo_distinto = carga

    if mensaje is None:
        raise AssertionError(f"No llegó ningún mensaje en {tema!r} en {plazo_ms} ms.")
    if ultimo_distinto is not None:
        raise AssertionError(
            f"En {tema!r} se esperaba {mensaje!r} en {plazo_ms} ms, pero llegó {ultimo_distinto!r}."
        )
    raise AssertionError(f"No llegó {mensaje!r} en {tema!r} en {plazo_ms} ms.")


def no_llega_mensaje(sesion: SesionPasos, tema: str, durante_ms: int) -> None:
    """Falla si llega algún mensaje en ``tema`` durante ``durante_ms``.

    Los mensajes retenidos se ignoran: el bróker los entrega al suscribirse y reflejan un
    estado anterior, no una publicación durante el paso (por ejemplo, el ``Online`` de la LWT).
    """
    sesion.empezar_paso()
    sesion.asegurar_suscripcion(tema)
    limite = sesion.reloj() + durante_ms / 1000.0
    while (restante := limite - sesion.reloj()) > 0:
        recibido = sesion.esperar_en_cola(tema, restante)
        if recibido is None:
            return
        _, carga, retenido = recibido
        if retenido:
            continue
        raise AssertionError(
            f"No debía llegar ningún mensaje a {tema!r} en {durante_ms} ms, pero llegó {carga!r}."
        )


def _igual_estricto(actual: Any, esperado: Any) -> bool:
    if isinstance(actual, bool) or isinstance(esperado, bool):
        return type(actual) is type(esperado) and actual == esperado
    return actual == esperado


def _extraer_campo(payload: str, campo: str | None) -> Any:
    if campo is None:
        return payload
    try:
        dato: Any = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"La carga útil no es JSON válido ({exc}): {payload!r}") from exc
    for parte in campo.split("."):
        if isinstance(dato, dict) and parte in dato:
            dato = dato[parte]
        else:
            raise AssertionError(f"El campo {campo!r} no existe en el JSON recibido: {payload!r}")
    return dato


def comparar_contenido(
    sesion: SesionPasos,
    tema: str,
    comprobaciones: list[dict[str, Any]],
) -> None:
    """Aplica las comprobaciones sobre el último mensaje recibido en ``tema``."""
    sesion.empezar_paso()
    if tema not in sesion.ultimos_mensajes:
        raise AssertionError(f"No hay ningún mensaje previo recibido en {tema!r} para comparar.")
    payload = sesion.ultimos_mensajes[tema]

    for comp in comprobaciones:
        campo = comp.get("campo")
        valor = _extraer_campo(payload, campo)
        etiqueta = f"campo {campo!r}" if campo else "carga útil"

        if "igual" in comp:
            esperado = comp["igual"]
            assert _igual_estricto(valor, esperado), f"{etiqueta}: se esperaba {esperado!r}, recibido {valor!r}."
        if "uno_de" in comp:
            opciones = comp["uno_de"]
            assert any(_igual_estricto(valor, op) for op in opciones), (
                f"{etiqueta}: {valor!r} no está entre los valores permitidos {opciones!r}."
            )
        if "minimo" in comp:
            minimo = comp["minimo"]
            assert isinstance(valor, (int, float)) and not isinstance(valor, bool), (
                f"{etiqueta}: se esperaba número >= {minimo}, recibido {valor!r}."
            )
            assert valor >= minimo, f"{etiqueta}: {valor} es menor que el mínimo {minimo}."
        if "maximo" in comp:
            maximo = comp["maximo"]
            assert isinstance(valor, (int, float)) and not isinstance(valor, bool), (
                f"{etiqueta}: se esperaba número <= {maximo}, recibido {valor!r}."
            )
            assert valor <= maximo, f"{etiqueta}: {valor} es mayor que el máximo {maximo}."
        if "formato" in comp:
            patron = comp["formato"]
            assert re.search(patron, str(valor)) is not None, (
                f"{etiqueta}: {valor!r} no cumple el formato {patron!r}."
            )


def periodicidad(
    sesion: SesionPasos,
    tema: str,
    periodo_ms: int,
    tolerancia_ms: int,
    repeticiones: int,
) -> None:
    """Recibe ``repeticiones`` mensajes en ``tema`` y verifica los intervalos entre pares consecutivos."""
    sesion.empezar_paso()
    sesion.asegurar_suscripcion(tema)
    plazo_mensaje_s = (periodo_ms + tolerancia_ms) / 1000.0 + 1.0
    marcas: list[float] = []

    for indice in range(repeticiones):
        recibido = sesion.esperar_en_cola(tema, plazo_mensaje_s)
        if recibido is None:
            raise AssertionError(
                f"Periodicidad en {tema!r}: solo llegaron {indice} de {repeticiones} mensajes."
            )
        marca, carga, _ = recibido
        marcas.append(marca)
        sesion.ultimos_mensajes[tema] = carga

    minimo_ms = periodo_ms - tolerancia_ms
    maximo_ms = periodo_ms + tolerancia_ms
    for i in range(1, len(marcas)):
        intervalo_ms = (marcas[i] - marcas[i - 1]) * 1000.0
        assert minimo_ms <= intervalo_ms <= maximo_ms, (
            f"Intervalo {i} en {tema!r} fuera de rango: {intervalo_ms:.1f} ms "
            f"(esperado {periodo_ms} ± {tolerancia_ms} ms)."
        )


def last_will(
    sesion: SesionPasos,
    dispositivo: str,
    tema: str,
    mensaje: str,
    plazo_ms: int,
) -> None:
    """Provoca la desconexión abrupta del simulador y espera su mensaje de última voluntad."""
    sesion.empezar_paso()
    sesion.asegurar_suscripcion(tema)
    sesion.vaciar_cola(tema)
    publicar(sesion, f"sim/{dispositivo}/control", "desconectar")
    esperar_mensaje(sesion, tema, mensaje=mensaje, plazo_ms=plazo_ms)


def conectar_sin_credenciales(sesion: SesionPasos) -> None:
    """Intenta conectar sin usuario ni contraseña; pasa solo si el bróker rechaza la conexión."""
    sesion.empezar_paso()
    anonimo = sesion.fabrica_cliente()
    aceptada = anonimo.conectar(None, None)
    if aceptada:
        anonimo.desconectar()
    assert not aceptada, "El bróker aceptó una conexión sin credenciales."


def publicar_no_permitido(sesion: SesionPasos, tema: str, mensaje: str) -> None:
    """Publica con el usuario de pruebas en ``tema``; pasa solo si el bróker lo deniega."""
    sesion.preparar_publicacion()
    aceptada = sesion.cliente.publicar(tema, mensaje)
    assert not aceptada, f"El bróker permitió publicar en {tema!r} fuera de la ACL."
