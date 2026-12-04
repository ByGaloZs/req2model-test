"""Orden ``python -m req2model.generacion`` (tarea 3.3)."""

import json
import subprocess
import sys

import pytest
from conftest import FECHA, RAIZ, SCHEMA

from req2model.generacion.__main__ import main
from req2model.generacion.cliente import ClienteLLMFalso, SinCredenciales, llamar_submit, solo_texto


def _sin_credenciales(_modelo):
    raise SinCredenciales("no hay sesión de GitHub Copilot")


def test_sin_credenciales_no_crea_corridas(tmp_path, capsys):
    codigo = main(
        ["--dispositivo", "enchufe", "--rama", "herramienta", "--salidas", str(tmp_path)],
        crear_cliente=_sin_credenciales,
    )
    assert codigo != 0
    error = capsys.readouterr().err
    assert "credenciales" in error and "salidas guardadas" in error
    assert list(tmp_path.iterdir()) == []


def test_sin_credenciales_como_proceso(tmp_path):
    """La orden real, sin sesión de Copilot, termina con error y sin corridas."""
    entorno = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "COPILOT_SKIP_CLI_DOWNLOAD": "1"}
    proceso = subprocess.run(
        [sys.executable, "-m", "req2model.generacion", "--dispositivo", "enchufe", "--rama", "referencia",
         "--raiz", str(RAIZ), "--salidas", str(tmp_path / "salidas")],
        capture_output=True, text=True, env=entorno, timeout=120,
    )
    assert proceso.returncode != 0
    assert "credenciales" in proceso.stderr
    assert not (tmp_path / "salidas").exists() or not any((tmp_path / "salidas").iterdir())


def test_repeticiones_con_el_doble(tmp_path, ejemplo, capsys):
    clientes = []

    def crear(modelo):
        clientes.append(ClienteLLMFalso([llamar_submit(ejemplo)] * 2, modelo=modelo))
        return clientes[-1]

    codigo = main(
        ["--dispositivo", "enchufe", "--rama", "herramienta", "--repeticiones", "2",
         "--modelo", "m1", "--salidas", str(tmp_path)],
        crear_cliente=crear,
    )
    assert codigo == 0
    corridas = sorted(p.name for p in tmp_path.iterdir())
    assert [c.rsplit("-", 2)[1:] for c in corridas] == [["herramienta", "1"], ["herramienta", "2"]]
    for c in corridas:
        meta = json.loads((tmp_path / c / "meta.json").read_text(encoding="utf-8"))
        assert meta["llm"]["modelo"] == "m1" and meta["valida"] is True


def test_referencia_con_modelo_distinto_avisa(tmp_path, ejemplo, capsys):
    main(["--dispositivo", "enchufe", "--rama", "herramienta", "--modelo", "m1", "--salidas", str(tmp_path)],
         crear_cliente=lambda m: ClienteLLMFalso([llamar_submit(ejemplo)], modelo=m))
    codigo = main(["--dispositivo", "enchufe", "--rama", "referencia", "--modelo", "m2", "--salidas", str(tmp_path)],
                  crear_cliente=lambda m: ClienteLLMFalso([solo_texto("nada")], modelo=m))
    assert codigo == 0
    assert "aviso" in capsys.readouterr().err
    [referencia] = tmp_path.glob("*-referencia-1")
    meta = json.loads((referencia / "meta.json").read_text(encoding="utf-8"))
    assert meta["aviso_modelo"] == {"modelo_referencia": "m2", "modelos_herramienta": ["m1"]}


def test_dispositivo_sin_entradas(tmp_path):
    codigo = main(["--dispositivo", "no-existe", "--rama", "herramienta", "--salidas", str(tmp_path)],
                  crear_cliente=_sin_credenciales)
    assert codigo != 0 and list(tmp_path.iterdir()) == []


def test_elige_el_validador_real_si_existe(monkeypatch):
    import req2model.validacion as validacion
    from req2model.generacion.__main__ import validador_por_defecto

    schema = RAIZ / "schemas" / "descripcion.schema.json"
    if hasattr(validacion, "validar"):
        assert validador_por_defecto(schema) == (validacion.validar, "completo")
    else:
        validar, tipo = validador_por_defecto(schema)
        assert validar.__qualname__.startswith("validador_de_schema") and tipo == "solo_schema"

    real = lambda _d: []  # noqa: E731
    monkeypatch.setattr(validacion, "validar", real, raising=False)
    assert validador_por_defecto(schema) == (real, "completo")


@pytest.mark.parametrize("con_real", [False, True], ids=["doble", "real"])
def test_meta_guarda_el_validador(monkeypatch, tmp_path, ejemplo, con_real):
    import req2model.validacion as validacion
    from estructura_corrida import comprobar_estructura

    if con_real:
        monkeypatch.setattr(validacion, "validar", lambda _d: [], raising=False)
    else:
        monkeypatch.delattr(validacion, "validar", raising=False)
    codigo = main(["--dispositivo", "enchufe", "--rama", "herramienta", "--modelo", "m1", "--salidas", str(tmp_path)],
                  crear_cliente=lambda m: ClienteLLMFalso([llamar_submit(ejemplo)], modelo=m))
    assert codigo == 0
    (carpeta,) = tmp_path.iterdir()
    meta = comprobar_estructura(carpeta)
    assert meta["validador"] == ("completo" if con_real else "solo_schema")


def test_tipo_de_validador_desconocido(validador_schema, entradas, ejemplo):
    from req2model.generacion.generar import generar_herramienta

    with pytest.raises(ValueError, match="tipo_validador"):
        generar_herramienta(ClienteLLMFalso([llamar_submit(ejemplo)]), validador_schema, entradas, SCHEMA, FECHA,
                            tipo_validador="reglas")
