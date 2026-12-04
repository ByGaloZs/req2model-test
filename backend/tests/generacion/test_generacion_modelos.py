"""Lista de modelos de ``comprobar_sdk --modelos``, sin red.

Los modelos imitan la respuesta cruda de ``models.list``: ``supports.tool_calls`` en
snake_case y el coste en ``billing.tokenPrices``.
"""

import pytest

from req2model.generacion import comprobar_sdk
from req2model.generacion.copilot_sdk import describir_modelos


def modelo(id, herramientas=True, politica="enabled", entrada=100, salida=500):
    m = {"id": id, "name": id.upper(), "capabilities": {"supports": {}}, "policy": None, "billing": {}}
    if herramientas is not None:
        m["capabilities"]["supports"]["tool_calls"] = herramientas
    if politica:
        m["policy"] = {"state": politica, "terms": ""}
    if entrada is not None:
        m["billing"]["tokenPrices"] = {"inputPrice": entrada, "outputPrice": salida, "batchSize": 1000000}
    return m


def test_describe_y_marca_los_utilizables():
    filas = describir_modelos([
        modelo("sin-tools", herramientas=False),
        {"id": "auto", "capabilities": {}, "billing": {"discountPercent": 10}, "policy": None},
        modelo("bueno", entrada=10, salida=50),
        modelo("desactivado", politica="disabled"),
        modelo("sin-datos", herramientas=None, politica=None, entrada=None),
    ])
    assert [f["id"] for f in filas if f["utilizable"]] == ["bueno"]
    assert filas[0] == {
        "id": "bueno", "nombre": "BUENO", "herramientas": True, "politica": "enabled",
        "precio_entrada": 10, "precio_salida": 50, "utilizable": True,
    }
    sin_datos = next(f for f in filas if f["id"] == "sin-datos")
    assert sin_datos["herramientas"] is None and sin_datos["precio_entrada"] is None


def test_acepta_tool_calls_en_camel_case():
    m = modelo("x", herramientas=None)
    m["capabilities"]["supports"]["toolCalls"] = True
    assert describir_modelos([m])[0]["utilizable"]


def test_tabla_de_modelos():
    tabla = comprobar_sdk.tabla_modelos(describir_modelos([modelo("bueno", entrada=12.5, salida=50)]))
    cabecera, separador, fila = tabla.splitlines()
    assert cabecera.startswith("id (--modelo)") and set(separador) <= {"-", " "}
    assert fila.split() == ["bueno", "BUENO", "sí", "enabled", "12.5", "50", "sí"]


def test_orden_modelos_sin_enviar_mensajes(monkeypatch, capsys):
    pytest.importorskip("copilot")
    from req2model.generacion import copilot_sdk

    class Falso:
        def __init__(self, _modelo, comprobar_modelo=True):
            assert comprobar_modelo is False, "--modelos no debe exigir el modelo por defecto"
            self.modelos = describir_modelos([modelo("bueno")])
            self.cuenta = {"login": "alguien", "tipo": "token", "host": "https://github.com"}

        def herramientas_de_sesion(self, *_a):  # pragma: no cover - no debe llamarse
            raise AssertionError("--modelos no abre sesiones")

        def cerrar(self):
            pass

    monkeypatch.setattr(copilot_sdk, "ClienteCopilot", Falso)
    assert comprobar_sdk.main(["--modelos"]) == 0
    assert "bueno" in capsys.readouterr().out


def test_explica_el_rechazo_del_token():
    from req2model.generacion.copilot_sdk import motivo_rechazo

    error = RuntimeError(
        'JSON-RPC Error -32603: Request models.list failed with message: GenericFailure, '
        '{"kind":"http","status":400,"body":"checking third-party user token: bad request: '
        'Personal Access Tokens are not supported for this endpoint"}'
    )
    motivo = motivo_rechazo(error)
    assert "Copilot Requests" in motivo and "COPILOT_GITHUB_TOKEN" in motivo
    assert "headers" not in motivo


def test_lista_vacia_explica_la_causa(monkeypatch, capsys):
    pytest.importorskip("copilot")
    from req2model.generacion import copilot_sdk

    class Vacio:
        def __init__(self, _modelo, comprobar_modelo=True):
            self.modelos = []
            self.cuenta = {"login": "alguien", "tipo": "token", "host": None}

        def cerrar(self):
            pass

    monkeypatch.setattr(copilot_sdk, "ClienteCopilot", Vacio)
    assert comprobar_sdk.main(["--modelos"]) == 1
    salida = capsys.readouterr().out
    assert "cuenta: alguien" in salida and "ningún modelo" in salida
