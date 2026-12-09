"""``python -m req2model.evaluacion ejecutar``: cada corrida contra cada variante (spec ``evaluacion-hipotesis``).

Docker se sustituye por un doble que solo apunta las órdenes. La ejecución de las pruebas
es otro doble, o la real sobre las corridas de ejemplo, cuyas pruebas no necesitan bróker.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from datos_ejemplo import HERRAMIENTA, REFERENCIA, copiar_datos

from req2model.ejecucion import ejecutar as ejecucion
from req2model.ejecucion.flujo import ErrorDeTransformacion
from req2model.evaluacion import ejecutar as modulo
from req2model.evaluacion.__main__ import main
from req2model.evaluacion.ejecutar import ErrorDeEvaluacion, errores_de, evaluar, variantes_de

REPOSITORIO = Path(__file__).resolve().parents[2]


def _errores_md(raiz: Path, errores: list[str], dispositivo: str = "enchufe") -> None:
    filas = "\n".join(f"| `{e}` | REQ-00{i} (algo) | Comportamiento erróneo de `{e}`. |" for i, e in enumerate(errores, 1))
    archivo = raiz / "simuladores" / dispositivo / "errores.md"
    archivo.parent.mkdir(parents=True)
    archivo.write_text(
        f"# Errores inyectados\n\nSe activan con `ENCHUFE_ERRORES=E01`.\n\n"
        f"| Id | Requisito que incumple | Comportamiento erróneo |\n|---|---|---|\n{filas}\n",
        encoding="utf-8",
    )


@pytest.fixture
def raiz(tmp_path) -> Path:
    copiar_datos(tmp_path)
    _errores_md(tmp_path, ["E01", "E02"])
    return tmp_path


class Banco:
    """Doble de Docker y de la ejecución: apunta, en orden, los reinicios y las ejecuciones."""

    def __init__(self, falla_con: str | None = None) -> None:
        self.pasos: list[tuple[str, str]] = []
        self.ordenes: list[list[str]] = []
        self.falla_con = falla_con

    def lanzar(self, orden, *, cwd, env, check):
        assert check and (Path(cwd) / "salidas").is_dir()
        self.ordenes.append(orden)
        # El servicio es lo último de la orden y su variable de errores lleva su nombre.
        errores = env[f"{orden[-1].upper()}_ERRORES"]
        self.pasos.append(("reinicio", errores or "correcto"))
        if errores == self.falla_con:
            raise subprocess.CalledProcessError(1, orden)

    def ejecutar(self, carpeta, variante, restablecer):
        assert restablecer is True
        self.pasos.append((variante, carpeta.name))
        resultados = [{"prueba": "test_VER_001", "verifica": "REQ-001", "resultado": "pasa"}]
        archivo = carpeta / "resultados" / f"{variante}.json"
        archivo.parent.mkdir(exist_ok=True)
        archivo.write_text(json.dumps(resultados), encoding="utf-8")
        return ejecucion.Ejecucion(variante, resultados, archivo, "")


def _sin_restablecer(carpeta, variante, restablecer):
    """La ejecución real, sin tocar el simulador: las pruebas de ejemplo no lo usan."""
    return ejecucion.ejecutar(carpeta, variante, restablecer=False)


def test_los_errores_salen_de_la_tabla_de_errores_md(raiz):
    assert errores_de(raiz, "enchufe") == ["E01", "E02"]
    assert variantes_de(raiz, "enchufe") == ["correcto", "E01", "E02"]


def test_lee_los_errores_documentados_del_enchufe():
    errores = errores_de(REPOSITORIO, "enchufe")
    assert errores[0] == "E01"
    assert errores == sorted(set(errores))
    assert 5 <= len(errores) <= 10


def test_sin_errores_md_o_sin_filas_no_hay_evaluacion(raiz):
    with pytest.raises(ErrorDeEvaluacion, match="errores.md"):
        errores_de(raiz, "cerradura")
    (raiz / "simuladores" / "enchufe" / "errores.md").write_text("# Errores\n\nTodavía ninguno.\n", encoding="utf-8")
    with pytest.raises(ErrorDeEvaluacion, match="ninguna fila"):
        errores_de(raiz, "enchufe")


def test_reinicia_una_vez_por_variante_y_ejecuta_todas_las_corridas(raiz):
    banco = Banco()
    avisos = []
    escritos = evaluar(raiz, lanzar=banco.lanzar, ejecutar_pruebas=banco.ejecutar, avisar=avisos.append)

    assert banco.pasos == [
        ("reinicio", "correcto"), ("correcto", HERRAMIENTA), ("correcto", REFERENCIA),
        ("reinicio", "E01"), ("E01", HERRAMIENTA), ("E01", REFERENCIA),
        ("reinicio", "E02"), ("E02", HERRAMIENTA), ("E02", REFERENCIA),
        ("reinicio", "correcto"),
    ]  # fmt: skip
    assert escritos == 6
    assert set(map(tuple, banco.ordenes)) == {
        ("docker", "compose", "--profile", "evaluacion", "up", "-d", "--build", "--wait", "--wait-timeout", "60", "enchufe")
    }  # fmt: skip
    assert f"[E01] {HERRAMIENTA}: 1 pasa, 0 falla, 0 error" in avisos


def test_seis_errores_dejan_siete_archivos_de_resultados(tmp_path):
    copiar_datos(tmp_path)
    _errores_md(tmp_path, ["E01", "E02", "E03", "E04", "E05", "E06"])
    banco = Banco()

    evaluar(tmp_path, corridas=[HERRAMIENTA], lanzar=banco.lanzar, ejecutar_pruebas=_sin_restablecer, avisar=lambda _: None)

    resultados = tmp_path / "salidas" / HERRAMIENTA / "resultados"
    assert sorted(a.name for a in resultados.iterdir()) == [
        "E01.json", "E02.json", "E03.json", "E04.json", "E05.json", "E06.json", "correcto.json",
    ]  # fmt: skip
    for archivo in resultados.iterdir():
        assert [r["resultado"] for r in json.loads(archivo.read_text(encoding="utf-8"))] == ["pasa", "pasa", "falla"]
    assert not (tmp_path / "salidas" / REFERENCIA / "resultados").exists()


def test_con_la_variante_correcto_genera_el_informe_de_las_dos_ramas(raiz):
    evaluar(raiz, variantes=["correcto"], lanzar=Banco().lanzar, ejecutar_pruebas=_sin_restablecer, avisar=lambda _: None)
    for corrida, veredictos in [
        (HERRAMIENTA, ["cumple", "cumple", "falla", "sin_prueba"]),
        (REFERENCIA, ["cumple", "sin_prueba", "falla", "sin_prueba"]),
    ]:
        informe = json.loads((raiz / "salidas" / corrida / "informe.json").read_text(encoding="utf-8"))
        assert [r["veredicto"] for r in informe["requisitos"]] == veredictos


def test_un_error_inyectado_no_toca_el_informe(raiz):
    evaluar(raiz, variantes=["E01"], lanzar=Banco().lanzar, ejecutar_pruebas=_sin_restablecer, avisar=lambda _: None)
    assert (raiz / "salidas" / HERRAMIENTA / "resultados" / "E01.json").is_file()
    assert not (raiz / "salidas" / HERRAMIENTA / "informe.json").exists()


def test_no_repite_lo_que_ya_tiene_resultados(raiz):
    primero = Banco()
    evaluar(raiz, variantes=["correcto", "E01"], lanzar=primero.lanzar, ejecutar_pruebas=primero.ejecutar, avisar=lambda _: None)
    (raiz / "salidas" / REFERENCIA / "resultados" / "E01.json").unlink()

    segundo = Banco()
    avisos = []
    escritos = evaluar(raiz, lanzar=segundo.lanzar, ejecutar_pruebas=segundo.ejecutar, avisar=avisos.append)

    assert segundo.pasos == [
        ("reinicio", "E01"), ("E01", REFERENCIA),
        ("reinicio", "E02"), ("E02", HERRAMIENTA), ("E02", REFERENCIA),
        ("reinicio", "correcto"),
    ]  # fmt: skip
    assert escritos == 3
    assert "[correcto] ya estaba hecha en las 2 corridas" in avisos


def test_con_rehacer_lo_repite_todo(raiz):
    primero = Banco()
    evaluar(raiz, lanzar=primero.lanzar, ejecutar_pruebas=primero.ejecutar, avisar=lambda _: None)
    segundo = Banco()
    assert evaluar(raiz, rehacer=True, lanzar=segundo.lanzar, ejecutar_pruebas=segundo.ejecutar, avisar=lambda _: None) == 6
    assert segundo.pasos == primero.pasos


def test_si_lo_ultimo_ejecutado_es_un_error_deja_el_simulador_correcto(raiz):
    banco = Banco()
    evaluar(raiz, variantes=["E02", "correcto"], corridas=[HERRAMIENTA], lanzar=banco.lanzar, ejecutar_pruebas=banco.ejecutar, avisar=lambda _: None)
    assert banco.pasos == [("reinicio", "E02"), ("E02", HERRAMIENTA), ("reinicio", "correcto"), ("correcto", HERRAMIENTA)]

    (raiz / "salidas" / HERRAMIENTA / "resultados" / "E02.json").unlink()
    otro = Banco()
    evaluar(raiz, variantes=["E02", "correcto"], corridas=[HERRAMIENTA], lanzar=otro.lanzar, ejecutar_pruebas=otro.ejecutar, avisar=lambda _: None)
    assert otro.pasos == [("reinicio", "E02"), ("E02", HERRAMIENTA), ("reinicio", "correcto")]


def test_si_docker_falla_se_interrumpe_e_intenta_dejar_el_simulador_correcto(raiz):
    banco = Banco(falla_con="E01")
    with pytest.raises(ErrorDeEvaluacion, match="variante E01"):
        evaluar(raiz, lanzar=banco.lanzar, ejecutar_pruebas=banco.ejecutar, avisar=lambda _: None)
    assert banco.pasos == [
        ("reinicio", "correcto"), ("correcto", HERRAMIENTA), ("correcto", REFERENCIA),
        ("reinicio", "E01"), ("reinicio", "correcto"),
    ]  # fmt: skip


def test_sin_docker_instalado_lo_dice(raiz):
    def lanzar(orden, **_):
        raise FileNotFoundError("docker")

    with pytest.raises(ErrorDeEvaluacion, match="no se ha podido arrancar el simulador enchufe"):
        evaluar(raiz, lanzar=lanzar, ejecutar_pruebas=Banco().ejecutar, avisar=lambda _: None)


def test_transforma_la_corrida_de_la_herramienta_que_no_tiene_pruebas(raiz, monkeypatch):
    pruebas = raiz / "salidas" / HERRAMIENTA / "pruebas"
    guardadas = raiz / "pruebas-guardadas"
    shutil.move(pruebas, guardadas)
    transformadas = []

    def transformar(carpeta, _raiz):
        transformadas.append(carpeta.name)
        shutil.copytree(guardadas, carpeta / "pruebas")

    monkeypatch.setattr(modulo, "transformar", transformar)
    banco = Banco()
    evaluar(raiz, variantes=["correcto"], lanzar=banco.lanzar, ejecutar_pruebas=banco.ejecutar, avisar=lambda _: None)
    assert transformadas == [HERRAMIENTA]
    assert banco.pasos == [("reinicio", "correcto"), ("correcto", HERRAMIENTA), ("correcto", REFERENCIA)]


def test_omite_la_corrida_que_no_se_puede_transformar(raiz, monkeypatch):
    shutil.rmtree(raiz / "salidas" / HERRAMIENTA / "pruebas")

    def transformar(carpeta, _raiz):
        raise ErrorDeTransformacion("la descripción no es válida")

    monkeypatch.setattr(modulo, "transformar", transformar)
    banco = Banco()
    avisos = []
    evaluar(raiz, variantes=["correcto"], lanzar=banco.lanzar, ejecutar_pruebas=banco.ejecutar, avisar=avisos.append)
    assert banco.pasos == [("reinicio", "correcto"), ("correcto", REFERENCIA)]
    assert f"{HERRAMIENTA}: se omite, la descripción no es válida" in avisos


def _corrida_de_la_cerradura(raiz: Path, corrida: str, nombre: str) -> None:
    """Copia una corrida de ejemplo y la presenta como corrida de la cerradura."""
    carpeta = raiz / "salidas" / nombre
    shutil.copytree(raiz / "salidas" / corrida, carpeta)
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    (carpeta / "meta.json").write_text(json.dumps({**meta, "corrida": nombre, "dispositivo": "cerradura"}), encoding="utf-8")


def test_la_cerradura_usa_su_servicio_su_variable_y_solo_sus_corridas(raiz):
    _errores_md(raiz, ["E01", "E02", "E03"], "cerradura")
    _corrida_de_la_cerradura(raiz, HERRAMIENTA, "20261208-2155-cerradura-herramienta-1")
    _corrida_de_la_cerradura(raiz, REFERENCIA, "20261208-2158-cerradura-referencia-1")
    entornos = []
    banco = Banco()

    def lanzar(orden, **k):
        entornos.append({v: k["env"].get(v) for v in ("CERRADURA_ERRORES", "ENCHUFE_ERRORES")})
        banco.lanzar(orden, **k)

    escritos = evaluar(raiz, "cerradura", lanzar=lanzar, ejecutar_pruebas=banco.ejecutar, avisar=lambda _: None)

    h, r = "20261208-2155-cerradura-herramienta-1", "20261208-2158-cerradura-referencia-1"
    assert banco.pasos == [
        ("reinicio", "correcto"), ("correcto", h), ("correcto", r),
        ("reinicio", "E01"), ("E01", h), ("E01", r),
        ("reinicio", "E02"), ("E02", h), ("E02", r),
        ("reinicio", "E03"), ("E03", h), ("E03", r),
        ("reinicio", "correcto"),
    ]  # fmt: skip
    assert escritos == 8
    # Solo se toca la variable de la cerradura, y el servicio que se reinicia es el suyo.
    assert [e["CERRADURA_ERRORES"] for e in entornos] == ["", "E01", "E02", "E03", ""]
    assert {e["ENCHUFE_ERRORES"] for e in entornos} == {None}
    assert {tuple(o[:4]) + (o[-1],) for o in banco.ordenes} == {("docker", "compose", "--profile", "evaluacion", "cerradura")}
    # Las corridas del enchufe no se tocan.
    assert not (raiz / "salidas" / HERRAMIENTA / "resultados").exists()


def test_el_enchufe_da_lo_mismo_haya_o_no_corridas_de_la_cerradura(raiz, tmp_path_factory):
    def resultados_del_enchufe(carpeta: Path) -> dict[str, list]:
        evaluar(carpeta, lanzar=Banco().lanzar, ejecutar_pruebas=_sin_restablecer, avisar=lambda _: None)
        return {
            f"{corrida}/{archivo.name}": json.loads(archivo.read_text(encoding="utf-8"))
            for corrida in (HERRAMIENTA, REFERENCIA)
            for archivo in sorted((carpeta / "salidas" / corrida / "resultados").iterdir())
        }

    solo = tmp_path_factory.mktemp("solo-enchufe")
    copiar_datos(solo)
    _errores_md(solo, ["E01", "E02"])
    antes = resultados_del_enchufe(solo)

    _errores_md(raiz, ["E01", "E02", "E03"], "cerradura")
    _corrida_de_la_cerradura(raiz, HERRAMIENTA, "20261208-2155-cerradura-herramienta-1")
    despues = resultados_del_enchufe(raiz)

    assert sorted(antes) == [f"{c}/{v}.json" for c in (HERRAMIENTA, REFERENCIA) for v in ("E01", "E02", "correcto")]
    assert despues == antes
    assert not (raiz / "salidas" / "20261208-2155-cerradura-herramienta-1" / "resultados").exists()


def test_corrida_o_dispositivo_que_no_existen(raiz):
    with pytest.raises(ErrorDeEvaluacion, match="20261206-1030-enchufe-herramienta-9"):
        evaluar(raiz, corridas=["20261206-1030-enchufe-herramienta-9"], lanzar=Banco().lanzar)
    _errores_md(raiz, ["E01"], "cerradura")
    with pytest.raises(ErrorDeEvaluacion, match="no hay corridas de cerradura"):
        evaluar(raiz, "cerradura", lanzar=Banco().lanzar)


def test_la_orden_ejecuta_la_evaluacion_y_dice_cuanto_ha_escrito(raiz, monkeypatch, capsys):
    banco = Banco()
    monkeypatch.setattr(modulo.subprocess, "run", banco.lanzar)
    monkeypatch.setattr(modulo, "ejecutar", banco.ejecutar)

    assert main(["ejecutar", "--raiz", str(raiz), "--variante", "E02", "--corrida", REFERENCIA]) == 0

    assert banco.pasos == [("reinicio", "E02"), ("E02", REFERENCIA), ("reinicio", "correcto")]
    salida = capsys.readouterr().out
    assert f"[E02] {REFERENCIA}: 1 pasa, 0 falla, 0 error" in salida
    assert "evaluación: 1 archivos de resultados escritos" in salida


def test_la_orden_termina_con_error_si_falta_errores_md(tmp_path, capsys):
    copiar_datos(tmp_path)
    assert main(["ejecutar", "--raiz", str(tmp_path)]) == 1
    assert "errores.md" in capsys.readouterr().err


def test_la_orden_rechaza_una_variante_mal_escrita(capsys):
    with pytest.raises(SystemExit) as salida:
        main(["ejecutar", "--variante", "e3"])
    assert salida.value.code == 2
    assert "--variante" in capsys.readouterr().err
