"""Doble del LLM, doble del validador y bucle de corrección (tareas 2.1 y 2.2)."""

from conftest import FECHA, SCHEMA

from req2model.generacion.cliente import ClienteLLMFalso, Herramienta, llamar_submit, solo_texto
from req2model.generacion.generar import generar_herramienta

TEMA_NO_DECLARADO = {
    "ruta": "/verificaciones/0/pasos/1",
    "codigo": "tema_no_declarado",
    "mensaje": "El tema cmnd/enchufe/Power2 no está en temas.",
}


# --- 2.1 Doble del LLM ------------------------------------------------------


def test_el_doble_reproduce_la_secuencia_configurada(ejemplo):
    recibidos = []
    herramienta = Herramienta("submit_model", "", {}, lambda a: recibidos.append(a) or "ok")
    cliente = ClienteLLMFalso([solo_texto("hola"), llamar_submit(ejemplo, texto="envío")])
    sesion = cliente.abrir_sesion("sistema", [herramienta])

    assert sesion.enviar("uno") == "hola"
    assert recibidos == []
    assert sesion.enviar("dos") == "envío"
    assert recibidos == [{"descripcion": ejemplo}]
    assert sesion.mensajes == ["uno", "dos"]
    assert sesion.resultados_herramienta == ["ok"]
    assert cliente.turnos_restantes == 0


# --- Doble del validador ----------------------------------------------------


def test_el_doble_del_validador_acepta_el_ejemplo(validador_schema, ejemplo):
    assert validador_schema(ejemplo) == []


def test_el_doble_del_validador_devuelve_errores_del_contrato(validador_schema, sin_plazo):
    errores = validador_schema(sin_plazo)
    assert errores
    assert all(set(e) == {"ruta", "codigo", "mensaje"} for e in errores)
    assert all(e["codigo"] == "schema" for e in errores)
    assert any(e["ruta"].startswith("/verificaciones/0/pasos/2") for e in errores)
    assert any("plazo_ms" in e["mensaje"] for e in errores)


# --- 2.2 Bucle --------------------------------------------------------------


def _generar(cliente, validador, entradas, **kw):
    return generar_herramienta(cliente, validador, entradas, SCHEMA, FECHA, **kw)


def test_solo_ofrece_submit_model(validador_schema, entradas, ejemplo):
    cliente = ClienteLLMFalso([llamar_submit(ejemplo)])
    _generar(cliente, validador_schema, entradas)
    assert list(cliente.sesiones[0].herramientas) == ["submit_model"]


def test_valida_a_la_primera(validador_schema, entradas, ejemplo):
    cliente = ClienteLLMFalso([llamar_submit(ejemplo)])
    corrida = _generar(cliente, validador_schema, entradas)

    assert corrida.valida is True
    assert corrida.intentos == 1
    assert corrida.descripcion == ejemplo
    assert corrida.validacion == [{"intento": 1, "errores": []}]
    assert cliente.sesiones[0].cerrada


def test_correccion_en_el_segundo_intento(entradas, ejemplo):
    respuestas = iter([[TEMA_NO_DECLARADO], []])
    validador = lambda _d: next(respuestas)  # noqa: E731
    cliente = ClienteLLMFalso([llamar_submit(ejemplo), llamar_submit(ejemplo)])
    corrida = _generar(cliente, validador, entradas)

    assert corrida.valida is True
    assert corrida.intentos == 2
    assert [i.tipo for i in corrida.intercambios] == ["usuario", "correccion"]
    # submit_model devuelve los errores al LLM y la corrección los repite.
    sesion = cliente.sesiones[0]
    assert "tema_no_declarado" in sesion.resultados_herramienta[0]
    assert "tema_no_declarado" in sesion.mensajes[1]
    assert corrida.validacion[0]["errores"] == [TEMA_NO_DECLARADO]


def test_intentos_agotados(validador_schema, entradas, sin_plazo):
    ultima = dict(sin_plazo, dispositivo={"id": "enchufe", "nombre": "Último"})
    cliente = ClienteLLMFalso([llamar_submit(sin_plazo), llamar_submit(sin_plazo), llamar_submit(ultima)])
    corrida = _generar(cliente, validador_schema, entradas)

    assert corrida.valida is False
    assert corrida.intentos == 3
    assert corrida.descripcion == ultima
    assert [v["intento"] for v in corrida.validacion] == [1, 2, 3]
    assert all(v["errores"] for v in corrida.validacion)
    assert cliente.turnos_restantes == 0


def test_max_intentos_configurable(validador_schema, entradas, sin_plazo):
    cliente = ClienteLLMFalso([llamar_submit(sin_plazo)] * 5)
    corrida = _generar(cliente, validador_schema, entradas, max_intentos=5)
    assert corrida.intentos == 5 and corrida.valida is False


def test_respuesta_sin_submit_model(validador_schema, entradas, ejemplo):
    import json

    cliente = ClienteLLMFalso([solo_texto(json.dumps(ejemplo)), llamar_submit(ejemplo)])
    corrida = _generar(cliente, validador_schema, entradas)

    assert corrida.valida is True
    assert corrida.intentos == 2
    assert corrida.validacion[0]["errores"][0]["codigo"] == "sin_submit_model"
    assert "submit_model" in cliente.sesiones[0].mensajes[1]


def test_el_texto_libre_nunca_es_la_descripcion(validador_schema, entradas, ejemplo):
    import json

    cliente = ClienteLLMFalso([solo_texto(json.dumps(ejemplo))] * 3)
    corrida = _generar(cliente, validador_schema, entradas)
    assert corrida.valida is False
    assert corrida.descripcion is None


def test_acepta_la_descripcion_como_cadena_json(validador_schema, entradas, ejemplo):
    import json

    cliente = ClienteLLMFalso([llamar_submit(json.dumps(ejemplo))])
    corrida = _generar(cliente, validador_schema, entradas)
    assert corrida.valida is True and corrida.descripcion == ejemplo


def test_llamada_sin_descripcion(validador_schema, entradas, ejemplo):
    from req2model.generacion.cliente import Turno

    cliente = ClienteLLMFalso([Turno(llamada={"otra": 1}), llamar_submit(ejemplo)])
    corrida = _generar(cliente, validador_schema, entradas)
    assert corrida.validacion[0]["errores"] == [
        {"ruta": "", "codigo": "sin_descripcion", "mensaje": "Falta el argumento 'descripcion' de submit_model."}
    ]
    assert corrida.valida is True and corrida.intentos == 2


def test_cadena_que_no_es_json(validador_schema, entradas):
    cliente = ClienteLLMFalso([llamar_submit("{roto")] * 3)
    corrida = _generar(cliente, validador_schema, entradas)
    assert corrida.validacion[0]["errores"][0]["codigo"] == "json_invalido"
    assert corrida.validacion[0]["errores"][0]["ruta"] == ""
