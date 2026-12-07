"""Doble en memoria del bróker MQTT y dispositivo de juguete para pruebas. **Sin IA.**"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable


class BrokerMemoria:
    """Bróker MQTT en memoria con autenticación, ACL, mensajes retenidos y reloj configurable."""

    def __init__(
        self,
        permitir_anonimos: bool = False,
        credenciales: dict[str, str] | None = None,
        acl_escritura: dict[str, tuple[str, ...]] | None = None,
        acl_lectura: dict[str, tuple[str, ...]] | None = None,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self.permitir_anonimos = permitir_anonimos
        self.credenciales = dict(
            credenciales or {"pruebas": "pruebas-prueba-local", "enchufe": "enchufe-prueba-local"}
        )
        self.acl_escritura = dict(
            acl_escritura
            or {
                "pruebas": ("cmnd/enchufe/", "sim/enchufe/control"),
                "enchufe": ("stat/enchufe/", "tele/enchufe/"),
            }
        )
        # Sin ACL de lectura, cualquier usuario autenticado puede suscribirse a cualquier tema.
        self.acl_lectura = dict(acl_lectura) if acl_lectura is not None else None
        self.reloj = reloj
        self._lock = threading.Lock()
        self._retenidos: dict[str, str] = {}
        self._clientes: list[ClienteMQTTMemoria] = []
        self._observadores: list[Callable[[str, str, bool], None]] = []

    def registrar_observador(self, fn: Callable[[str, str, bool], None]) -> None:
        with self._lock:
            self._observadores.append(fn)

    def autenticar(self, usuario: str | None, contrasena: str | None) -> bool:
        if usuario is None:
            return self.permitir_anonimos
        return self.credenciales.get(usuario) == contrasena

    def puede_publicar(self, usuario: str | None, tema: str) -> bool:
        if usuario is None:
            return self.permitir_anonimos
        prefijos = self.acl_escritura.get(usuario)
        if prefijos is None:
            return False
        return any(tema == p or tema.startswith(p) for p in prefijos)

    def puede_suscribirse(self, usuario: str | None, tema: str) -> bool:
        if self.acl_lectura is None:
            return True
        prefijos = self.acl_lectura.get(usuario or "", ())
        return any(tema == p or tema.startswith(p) for p in prefijos)

    def publicar(self, usuario: str | None, tema: str, mensaje: str, retenido: bool = False) -> bool:
        if not self.puede_publicar(usuario, tema):
            return False
        marca = self.reloj()
        with self._lock:
            if retenido:
                self._retenidos[tema] = mensaje
            clientes = list(self._clientes)
            observadores = list(self._observadores)

        # Como en MQTT (sin retain-as-published), a los suscriptores ya conectados el mensaje
        # les llega sin la marca de retenido; esa marca solo la llevan los que se entregan al suscribirse.
        for cliente in clientes:
            cliente._entregar(tema, mensaje, False, marca)
        for obs in observadores:
            obs(tema, mensaje, retenido)
        return True

    def agregar_cliente(self, cliente: ClienteMQTTMemoria) -> None:
        with self._lock:
            self._clientes.append(cliente)

    def quitar_cliente(self, cliente: ClienteMQTTMemoria) -> None:
        with self._lock:
            if cliente in self._clientes:
                self._clientes.remove(cliente)

    def entregar_retenidos(self, cliente: ClienteMQTTMemoria, tema: str) -> None:
        with self._lock:
            valor = self._retenidos.get(tema)
        if valor is not None:
            cliente._entregar(tema, valor, True, self.reloj())

    def fabrica(self) -> Callable[[], ClienteMQTTMemoria]:
        def crear() -> ClienteMQTTMemoria:
            return ClienteMQTTMemoria(self)

        return crear


class ClienteMQTTMemoria:
    """Cliente MQTT en memoria compatible con ``req2model.transformacion.pasos.ClienteMQTT``."""

    def __init__(self, broker: BrokerMemoria) -> None:
        self.broker = broker
        self.usuario: str | None = None
        self.conectado = False
        self._suscripciones: set[str] = set()
        self._callback: Callable[[str, str, bool, float], None] | None = None

    def al_recibir(self, callback: Callable[[str, str, bool, float], None]) -> None:
        self._callback = callback

    def conectar(self, usuario: str | None = None, contrasena: str | None = None) -> bool:
        if not self.broker.autenticar(usuario, contrasena):
            return False
        self.usuario = usuario
        self.conectado = True
        self.broker.agregar_cliente(self)
        return True

    def desconectar(self) -> None:
        self.conectado = False
        self.broker.quitar_cliente(self)

    def suscribir(self, tema: str) -> None:
        if not self.broker.puede_suscribirse(self.usuario, tema):
            raise PermissionError(f"El bróker denegó la suscripción a {tema!r}.")
        self._suscripciones.add(tema)
        self.broker.entregar_retenidos(self, tema)

    def publicar(self, tema: str, mensaje: str, retenido: bool = False) -> bool:
        if not self.conectado:
            return False
        return self.broker.publicar(self.usuario, tema, mensaje, retenido=retenido)

    def _entregar(self, tema: str, mensaje: str, retenido: bool, marca_tiempo: float) -> None:
        if self.conectado and tema in self._suscripciones and self._callback is not None:
            self._callback(tema, mensaje, retenido, marca_tiempo)


class DispositivoJugueteEnchufe:
    """Simulador mínimo en memoria que responde al contrato de ``ejemplos/enchufe.descripcion.json``."""

    def __init__(self, broker: BrokerMemoria, periodo_telemetria_s: float = 0.05) -> None:
        self.broker = broker
        self.periodo_telemetria_s = periodo_telemetria_s
        self.estado = "OFF"
        self.tele_period = 10
        self._timer_lock = threading.Lock()
        self._parado = threading.Event()
        self._hilo: threading.Thread | None = None
        self.broker.publicar("enchufe", "tele/enchufe/LWT", "Online", retenido=True)
        self.broker.registrar_observador(self._al_recibir)

    def iniciar_telemetria(self) -> None:
        """Emite telemetría periódica en segundo plano (opcional)."""
        if self._hilo is not None:
            return

        def _bucle() -> None:
            while not self._parado.wait(self.periodo_telemetria_s):
                carga = json.dumps(
                    {
                        "Time": "2026-12-06T12:00:00",
                        "Uptime": "0T00:01:00",
                        "UptimeSec": 60,
                        "POWER": self.estado,
                    },
                    separators=(",", ":"),
                )
                self.broker.publicar("enchufe", "tele/enchufe/STATE", carga)

        self._hilo = threading.Thread(target=_bucle, daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        self._parado.set()
        if self._hilo is not None:
            self._hilo.join(timeout=1.0)

    def _al_recibir(self, tema: str, carga: str, _retenido: bool) -> None:
        if tema == "cmnd/enchufe/POWER":
            orden = carga.strip().upper()
            if orden in ("ON", "1"):
                self.estado = "ON"
            elif orden in ("OFF", "0"):
                self.estado = "OFF"
            elif orden in ("TOGGLE", "2"):
                self.estado = "OFF" if self.estado == "ON" else "ON"
            elif orden != "":
                return
            self.broker.publicar(
                "enchufe",
                "stat/enchufe/RESULT",
                json.dumps({"POWER": self.estado}, separators=(",", ":")),
            )
            self.broker.publicar("enchufe", "stat/enchufe/POWER", self.estado)
        elif tema == "cmnd/enchufe/TelePeriod":
            valor = int(carga.strip())
            self.tele_period = valor
            self.broker.publicar(
                "enchufe",
                "stat/enchufe/RESULT",
                json.dumps({"TelePeriod": valor}, separators=(",", ":")),
            )
            self.iniciar_telemetria()
        elif tema == "sim/enchufe/control" and carga.strip() == "desconectar":
            self.broker.publicar("enchufe", "tele/enchufe/LWT", "Offline", retenido=True)
