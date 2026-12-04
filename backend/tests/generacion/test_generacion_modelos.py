"""Lista de modelos de ``comprobar_sdk --modelos``, sin red.

Los modelos imitan la respuesta cruda de ``models.list``: ``supports.tool_calls`` en
snake_case y el coste en ``billing.tokenPrices``.
"""

from types import SimpleNamespace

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


class _RpcFalso:
    def __init__(self, respuesta):
        self.respuesta = respuesta

    async def request(self, metodo, _params):
        assert metodo == "models.list"
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return {"models": self.respuesta}


@pytest.fixture
def copilot_falso(monkeypatch, tmp_path):
    """Sustituye ``CopilotClient`` por uno que no abre red y devuelve los modelos indicados."""
    copilot = pytest.importorskip("copilot")
    monkeypatch.setenv("REQ2MODEL_COPILOT_HOME", str(tmp_path))
    for variable in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        monkeypatch.delenv(variable, raising=False)
    creados = []

    def preparar(respuesta):
        class ClienteFalso:
            def __init__(self, **_opciones):
                self._client = _RpcFalso(respuesta)
                self.parado = False
                creados.append(self)

            async def start(self):
                pass

            async def get_auth_status(self):
                return SimpleNamespace(
                    is_authenticated=True, login="alguien", auth_type="token",
                    host="https://github.com", status_message=None,
                )

            async def stop(self):
                self.parado = True

        monkeypatch.setattr(copilot, "CopilotClient", ClienteFalso)
        monkeypatch.setattr(copilot.RuntimeConnection, "for_default", staticmethod(lambda **_k: None))
        return creados

    return preparar


def test_arranque_acepta_un_modelo_de_la_cuenta(copilot_falso):
    from req2model.generacion.copilot_sdk import ClienteCopilot

    copilot_falso([modelo("gpt-6-luna")])
    cliente = ClienteCopilot("gpt-6-luna")
    assert [f["id"] for f in cliente.modelos] == ["gpt-6-luna"]
    assert cliente.cuenta["login"] == "alguien"
    cliente.cerrar()


@pytest.mark.parametrize(
    ("respuesta", "esperado"),
    [
        ([modelo("claude-haiku-4.5")], "no está disponible en esta cuenta"),
        ([], "ningún modelo"),
        (
            RuntimeError(
                'Request models.list failed: {"kind":"http","status":400,"body":"checking '
                'third-party user token: Personal Access Tokens are not supported for this endpoint"}'
            ),
            "Copilot Requests",
        ),
    ],
    ids=["modelo-ausente", "lista-vacia", "token-rechazado"],
)
def test_arranque_rechaza_y_cierra(copilot_falso, respuesta, esperado):
    from req2model.generacion.cliente import SinCredenciales
    from req2model.generacion.copilot_sdk import ClienteCopilot

    creados = copilot_falso(respuesta)
    with pytest.raises(SinCredenciales, match=esperado) as e:
        ClienteCopilot("gpt-6-luna")
    assert "status" not in str(e.value)
    assert creados[0].parado, "el cliente debe pararse al rechazar"


def test_modelos_no_exige_el_modelo(copilot_falso):
    from req2model.generacion.copilot_sdk import ClienteCopilot

    copilot_falso([modelo("claude-haiku-4.5")])
    cliente = ClienteCopilot("gpt-6-luna", comprobar_modelo=False)
    assert [f["id"] for f in cliente.modelos] == ["claude-haiku-4.5"]
    cliente.cerrar()
