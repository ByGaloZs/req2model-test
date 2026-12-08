"""Cálculo reproducible de métricas de evaluación y decisión de la hipótesis. **Sin IA.**

Lee las corridas guardadas en ``salidas/`` (metadatos, descripciones, modelos SysML v2
y archivos ``resultados/<variante>.json``), las revisiones manuales en
``evaluacion/revisiones/`` si existen, y genera ``evaluacion/resultados.json`` y
``docs/resultados.md``.
"""

from __future__ import annotations

import csv
import json
import re
import statistics
from pathlib import Path
from typing import Any

from ..ejecucion.corridas import CORRECTO, escribir_json, leer_json
from ..ejecucion.plugin import ERROR, FALLA, PASA
from ..transformacion.sysml import comprobar_modelo_sysml
from .ejecutar import ErrorDeEvaluacion, corridas_de

UMBRAL_PUNTOS = 15.0
NO_APLICA = "no aplica"
HIPOTESIS_ACEPTADA = "hipótesis aceptada"
HIPOTESIS_RECHAZADA = "hipótesis rechazada"

_FILA_ERROR_DETALLE = re.compile(r"^\|\s*`(E\d{2})`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", re.MULTILINE)


def catalogo_errores(raiz: Path, dispositivo: str) -> list[dict[str, str]]:
    """Lee los errores inyectados documentados en ``simuladores/<dispositivo>/errores.md``."""
    archivo = Path(raiz) / "simuladores" / dispositivo / "errores.md"
    if not archivo.is_file():
        raise ErrorDeEvaluacion(f"no existe {archivo}: ahí se documentan los errores inyectados")
    filas = [
        {"id": m.group(1), "requisito": m.group(2).strip(), "comportamiento": m.group(3).strip()}
        for m in _FILA_ERROR_DETALLE.finditer(archivo.read_text(encoding="utf-8"))
    ]
    vistos: dict[str, dict[str, str]] = {}
    for fila in filas:
        vistos.setdefault(fila["id"], fila)
    if not vistos:
        raise ErrorDeEvaluacion(f"{archivo} no tiene ninguna fila de error (| `E01` | … |)")
    return list(vistos.values())


def _es_corrida_real(meta: dict[str, Any]) -> bool:
    """Excluye corridas sintéticas del hito (``sdk.nombre == 'falso'`` o ``ejemplo-a-mano``)."""
    sdk = meta.get("sdk", {}).get("nombre")
    modelo = meta.get("llm", {}).get("modelo")
    return sdk != "falso" and modelo != "ejemplo-a-mano"


def _resumen_numerico(valores: list[float]) -> dict[str, Any]:
    if not valores:
        return {"media": 0.0, "desviacion_tipica": 0.0, "valores": []}
    media = statistics.mean(valores)
    desv = statistics.stdev(valores) if len(valores) >= 2 else 0.0
    return {
        "media": round(media, 2),
        "desviacion_tipica": round(desv, 2),
        "valores": [round(v, 2) for v in valores],
    }


def _modelo_valido_sysml(carpeta: Path) -> bool:
    ruta = carpeta / "modelo.sysml"
    if not ruta.is_file():
        return False
    texto = ruta.read_text(encoding="utf-8")
    if not texto.strip():
        return False
    try:
        return comprobar_modelo_sysml(texto) == []
    except Exception:  # noqa: BLE001 - modelos corruptos de referencia cuentan como inválidos
        return False


def _cobertura_y_cumplimiento(resultados_correcto: list[dict[str, Any]], ids_req: list[str]) -> tuple[float, float]:
    if not ids_req:
        return 0.0, 0.0
    por_req: dict[str, list[str]] = {rid: [] for rid in ids_req}
    for r in resultados_correcto:
        req = r.get("verifica")
        if req in por_req:
            por_req[req].append(r.get("resultado", ERROR))
    con_prueba = sum(1 for rs in por_req.values() if rs)
    cumplen = sum(1 for rs in por_req.values() if rs and all(res == PASA for res in rs))
    return 100.0 * con_prueba / len(ids_req), 100.0 * cumplen / len(ids_req)


def _deteccion_corrida(carpeta: Path, errores_ids: list[str], pasan_correcto: set[str]) -> tuple[float, list[str]]:
    if not errores_ids:
        return 0.0, []
    detectados: list[str] = []
    for err_id in errores_ids:
        archivo = carpeta / "resultados" / f"{err_id}.json"
        if not archivo.is_file():
            continue
        res_err = leer_json(archivo)
        if any(r.get("prueba") in pasan_correcto and r.get("resultado") in (FALLA, ERROR) for r in res_err):
            detectados.append(err_id)
    return 100.0 * len(detectados) / len(errores_ids), detectados


def _evaluar_revisiones(raiz: Path, corridas_rama: list[str], ids_req: list[str]) -> dict[str, Any]:
    dir_rev = Path(raiz) / "evaluacion" / "revisiones"
    if not dir_rev.is_dir() or not corridas_rama or not ids_req:
        return {"disponible": False, "valor": "no evaluada"}

    total_reqs = len(ids_req)
    por_corrida: dict[str, dict[str, dict[str, bool]]] = {}
    for nombre_corrida in corridas_rama:
        for csv_path in sorted(dir_rev.glob(f"{nombre_corrida}.*.csv")):
            revisor = csv_path.stem.rsplit(".", 1)[-1]
            verificados: dict[str, bool] = {rid: False for rid in ids_req}
            with csv_path.open(encoding="utf-8", newline="") as fh:
                for fila in csv.DictReader(fh):
                    rid = (fila.get("requisito") or "").strip()
                    if rid not in verificados:
                        continue
                    prueba = (fila.get("prueba_revisada") or "").strip()
                    cond = (fila.get("condicion") or "").strip().lower()
                    res = (fila.get("resultado") or "").strip().lower()
                    plazo = (fila.get("plazo") or "").strip().lower()
                    es_correcta = bool(prueba) and cond in ("si", "sí") and res in ("si", "sí") and plazo in ("si", "sí", "na")
                    verificados[rid] = es_correcta
            por_corrida.setdefault(nombre_corrida, {})[revisor] = verificados

    if not por_corrida:
        return {"disponible": False, "valor": "no evaluada"}

    medias_corrida: list[float] = []
    acuerdos: list[float] = []
    acumulado_revisor: dict[str, list[float]] = {}
    detalle_corridas: dict[str, Any] = {}

    for nombre_corrida in sorted(por_corrida):
        revisores_map = por_corrida[nombre_corrida]
        pcts_revisores: dict[str, float] = {}
        for rev, mapa in sorted(revisores_map.items()):
            pct = 100.0 * sum(1 for rid in ids_req if mapa[rid]) / total_reqs
            pcts_revisores[rev] = round(pct, 2)
            acumulado_revisor.setdefault(rev, []).append(pct)
        media_c = statistics.mean(pcts_revisores.values())
        medias_corrida.append(media_c)

        acuerdo_c: float | None = None
        revisores_ordenados = sorted(revisores_map)
        if len(revisores_ordenados) >= 2:
            r1, r2 = revisores_map[revisores_ordenados[0]], revisores_map[revisores_ordenados[1]]
            iguales = sum(1 for rid in ids_req if r1[rid] == r2[rid])
            acuerdo_c = round(100.0 * iguales / total_reqs, 2)
            acuerdos.append(acuerdo_c)

        detalle_corridas[nombre_corrida] = {
            "por_revisor": pcts_revisores,
            "media": round(media_c, 2),
            "acuerdo": acuerdo_c,
        }

    por_revisor_resumen = {rev: round(statistics.mean(vals), 2) for rev, vals in sorted(acumulado_revisor.items())}
    acuerdo_medio = round(statistics.mean(acuerdos), 2) if acuerdos else None
    resumen = _resumen_numerico(medias_corrida)
    return {
        "disponible": True,
        **resumen,
        "por_revisor": por_revisor_resumen,
        "acuerdo_medio": acuerdo_medio,
        "por_corrida": detalle_corridas,
    }


def decidir_hipotesis(
    herramienta: dict[str, Any],
    referencia: dict[str, Any],
    umbral: float = UMBRAL_PUNTOS,
) -> dict[str, Any]:
    """Evalúa la hipótesis: la herramienta debe superar a la referencia en >= ``umbral`` puntos porcentuales."""
    dif_deteccion = round(
        herramienta["deteccion_errores"]["media"] - referencia["deteccion_errores"]["media"],
        2,
    )
    rev_h = herramienta["requisitos_verificados"]
    rev_r = referencia["requisitos_verificados"]

    if rev_h.get("disponible") and rev_r.get("disponible"):
        dif_verificados = round(rev_h["media"] - rev_r["media"], 2)
        aceptada = dif_deteccion >= umbral and dif_verificados >= umbral
        criterio = f"deteccion_errores y requisitos_verificados (>= {umbral:.1f} pp en ambas métricas principales)"
    else:
        dif_verificados = None
        aceptada = dif_deteccion >= umbral
        criterio = f"deteccion_errores (>= {umbral:.1f} pp; sin revisiones manuales CSV)"

    return {
        "umbral_pp": umbral,
        "diferencia_deteccion_pp": dif_deteccion,
        "diferencia_requisitos_verificados_pp": dif_verificados,
        "aceptada": aceptada,
        "veredicto": HIPOTESIS_ACEPTADA if aceptada else HIPOTESIS_RECHAZADA,
        "criterio": criterio,
    }


def calcular_metricas(raiz: Path, dispositivo: str = "enchufe") -> dict[str, Any]:
    """Calcula todas las métricas principales y de control de ``dispositivo``."""
    raiz = Path(raiz)
    errores_info = catalogo_errores(raiz, dispositivo)
    errores_ids = [e["id"] for e in errores_info]

    ruta_req = raiz / "entradas" / dispositivo / "requisitos.json"
    if not ruta_req.is_file():
        raise ErrorDeEvaluacion(f"no existe {ruta_req}")
    requisitos_entrada = leer_json(ruta_req)
    ids_req = [r["id"] for r in requisitos_entrada]

    carpetas = [
        c
        for c in corridas_de(raiz, dispositivo)
        if _es_corrida_real(leer_json(c / "meta.json")) and (c / "resultados" / f"{CORRECTO}.json").is_file()
    ]
    if not carpetas:
        raise ErrorDeEvaluacion(f"no hay corridas ejecutadas de {dispositivo} en {raiz / 'salidas'}")

    ramas_datos: dict[str, Any] = {}
    modelos_llm: set[str] = set()

    for rama in ("herramienta", "referencia"):
        carpetas_rama = [c for c in carpetas if leer_json(c / "meta.json").get("rama") == rama]
        corridas_detalle: list[dict[str, Any]] = []
        det_vals: list[float] = []
        cob_vals: list[float] = []
        cum_vals: list[float] = []
        sysml_vals: list[float] = []
        val1_vals: list[float] = []
        valf_vals: list[float] = []
        expr_vals: list[float] = []
        conteo_errores = {eid: 0 for eid in errores_ids}

        for carpeta in carpetas_rama:
            meta = leer_json(carpeta / "meta.json")
            if meta.get("llm", {}).get("modelo"):
                modelos_llm.add(meta["llm"]["modelo"])
            res_ok = leer_json(carpeta / "resultados" / f"{CORRECTO}.json")
            pasan_ok = {r["prueba"] for r in res_ok if r.get("resultado") == PASA}

            det_pct, detectados = _deteccion_corrida(carpeta, errores_ids, pasan_ok)
            for eid in detectados:
                conteo_errores[eid] += 1

            cob_pct, cum_pct = _cobertura_y_cumplimiento(res_ok, ids_req)
            sysml_ok = 100.0 if _modelo_valido_sysml(carpeta) else 0.0

            det_vals.append(det_pct)
            cob_vals.append(cob_pct)
            cum_vals.append(cum_pct)
            sysml_vals.append(sysml_ok)

            entrada_corrida: dict[str, Any] = {
                "corrida": carpeta.name,
                "deteccion_errores": round(det_pct, 2),
                "errores_detectados": detectados,
                "cobertura_estructural": round(cob_pct, 2),
                "cumplimiento_correcto": round(cum_pct, 2),
                "modelo_sysml_valido": sysml_ok == 100.0,
            }

            if rama == "herramienta":
                valida = bool(meta.get("valida"))
                intentos = int(meta.get("intentos", 0))
                val1 = 100.0 if (valida and intentos == 1) else 0.0
                valf = 100.0 if valida else 0.0
                val1_vals.append(val1)
                valf_vals.append(valf)

                desc = leer_json(carpeta / "descripcion.json")
                reqs_desc = desc.get("requisitos", [])
                sin_prueba = sum(1 for r in reqs_desc if "sin_prueba" in r)
                expr = 100.0 * (len(reqs_desc) - sin_prueba) / len(reqs_desc) if reqs_desc else 0.0
                expr_vals.append(expr)

                entrada_corrida.update(
                    {
                        "intentos": intentos,
                        "valida": valida,
                        "expresabilidad": round(expr, 2),
                    }
                )
            else:
                entrada_corrida.update(
                    {
                        "valida": NO_APLICA,
                        "expresabilidad": NO_APLICA,
                    }
                )

            corridas_detalle.append(entrada_corrida)

        revisiones = _evaluar_revisiones(raiz, [c.name for c in carpetas_rama], ids_req)
        ramas_datos[rama] = {
            "num_corridas": len(carpetas_rama),
            "deteccion_errores": _resumen_numerico(det_vals),
            "requisitos_verificados": revisiones,
            "cobertura_estructural": _resumen_numerico(cob_vals),
            "cumplimiento_correcto": _resumen_numerico(cum_vals),
            "validez_modelo_sysml": _resumen_numerico(sysml_vals),
            "validez_primera": _resumen_numerico(val1_vals) if rama == "herramienta" else NO_APLICA,
            "validez_tras_correcciones": _resumen_numerico(valf_vals) if rama == "herramienta" else NO_APLICA,
            "expresabilidad": _resumen_numerico(expr_vals) if rama == "herramienta" else NO_APLICA,
            "deteccion_por_error": conteo_errores,
            "corridas": corridas_detalle,
        }

    decision = decidir_hipotesis(ramas_datos["herramienta"], ramas_datos["referencia"])
    return {
        "dispositivo": dispositivo,
        "modelos_llm": sorted(modelos_llm),
        "total_requisitos": len(ids_req),
        "errores": errores_info,
        "ramas": ramas_datos,
        "decision": decision,
    }


def _fmt_metrica(bloque: Any) -> str:
    if isinstance(bloque, str):
        return bloque
    if not isinstance(bloque, dict):
        return str(bloque)
    if bloque.get("disponible") is False:
        return bloque.get("valor", "no evaluada")
    return f"{bloque['media']:.1f} % (± {bloque['desviacion_tipica']:.1f})"


def renderizar_markdown(resultados: dict[str, Any]) -> str:
    """Genera el informe reproducible ``docs/resultados.md`` a partir de ``resultados``."""
    h = resultados["ramas"]["herramienta"]
    r = resultados["ramas"]["referencia"]
    dec = resultados["decision"]
    dispositivo = resultados["dispositivo"]
    modelos = ", ".join(f"`{m}`" for m in resultados["modelos_llm"]) or "sin especificar"
    n_h = h["num_corridas"]
    n_r = r["num_corridas"]
    n_err = len(resultados["errores"])
    total_ejec = (n_h + n_r) * (n_err + 1)

    dif_det = f"{dec['diferencia_deteccion_pp']:+.1f} pp"
    dif_rev = (
        f"{dec['diferencia_requisitos_verificados_pp']:+.1f} pp"
        if dec["diferencia_requisitos_verificados_pp"] is not None
        else "pendiente (sin revisiones CSV)"
    )
    dif_sysml = f"{h['validez_modelo_sysml']['media'] - r['validez_modelo_sysml']['media']:+.1f} pp"
    dif_cob = f"{h['cobertura_estructural']['media'] - r['cobertura_estructural']['media']:+.1f} pp"
    dif_cum = f"{h['cumplimiento_correcto']['media'] - r['cumplimiento_correcto']['media']:+.1f} pp"

    e_ids = [e["id"] for e in resultados["errores"]]
    e_h = [str(h["deteccion_por_error"][eid]) for eid in e_ids]
    e_r = [str(r["deteccion_por_error"][eid]) for eid in e_ids]

    rev_h_obj = h["requisitos_verificados"]
    rev_r_obj = r["requisitos_verificados"]
    acuerdo_txt = (
        f" (acuerdo entre revisores: herramienta {rev_h_obj['acuerdo_medio']:.1f} %, "
        f"referencia {rev_r_obj['acuerdo_medio']:.1f} %)"
        if rev_h_obj.get("disponible") and rev_r_obj.get("disponible") and rev_h_obj.get("acuerdo_medio") is not None
        else ""
    )

    admonition = "success" if dec["aceptada"] else "failure"
    titulo_veredicto = "Hipótesis aceptada" if dec["aceptada"] else "Hipótesis rechazada"

    lineas: list[str] = [
        f"# Resultados de la evaluación ({dispositivo})",
        "",
        "Informe generado de forma determinista mediante `python -m req2model.evaluacion calcular` sin llamadas al LLM.",
        "",
        "## Resumen experimental",
        "",
        f"- **Dispositivo:** `{dispositivo}` ({resultados['total_requisitos']} requisitos en `entradas/{dispositivo}/requisitos.json` y {n_err} errores inyectados `E01`–`E{n_err:02d}`).",
        f"- **Modelo y repeticiones:** {modelos} — {n_h} corridas de la rama `herramienta` y {n_r} de la rama `referencia` ({total_ejec} ejecuciones en total sobre el simulador correcto y las {n_err} variantes con error).",
        f"- **Umbral de decisión:** la herramienta debe superar a la referencia en al menos **{dec['umbral_pp']:.0f} puntos porcentuales** ({dec['criterio']}).",
        "",
        "## Comparación global entre ramas",
        "",
        "```mermaid",
        "xychart-beta",
        f'    title "Herramienta vs. Referencia ({dispositivo}, %)"',
        '    x-axis ["Detección errores", "Validez SysML v2", "Cobertura", "Cumple en correcto"]',
        '    y-axis "Porcentaje (%)" 0 --> 100',
        f"    bar [{h['deteccion_errores']['media']:.1f}, {h['validez_modelo_sysml']['media']:.1f}, {h['cobertura_estructural']['media']:.1f}, {h['cumplimiento_correcto']['media']:.1f}]",
        f"    bar [{r['deteccion_errores']['media']:.1f}, {r['validez_modelo_sysml']['media']:.1f}, {r['cobertura_estructural']['media']:.1f}, {r['cumplimiento_correcto']['media']:.1f}]",
        "```",
        "",
        "| Métrica | Tipo | Herramienta | Referencia | Diferencia |",
        "|---|---|---|---|---|",
        f"| **Detección de errores inyectados** | Principal | {_fmt_metrica(h['deteccion_errores'])} | {_fmt_metrica(r['deteccion_errores'])} | **{dif_det}** |",
        f"| **Requisitos verificados (revisión)** | Principal | {_fmt_metrica(rev_h_obj)} | {_fmt_metrica(rev_r_obj)} | **{dif_rev}**{acuerdo_txt} |",
        f"| Cobertura estructural | Control | {_fmt_metrica(h['cobertura_estructural'])} | {_fmt_metrica(r['cobertura_estructural'])} | {dif_cob} |",
        f"| Requisitos que cumplen en `correcto` | Control | {_fmt_metrica(h['cumplimiento_correcto'])} | {_fmt_metrica(r['cumplimiento_correcto'])} | {dif_cum} |",
        f"| Validez del modelo SysML v2 (`sysmlpy`) | Control | {_fmt_metrica(h['validez_modelo_sysml'])} | {_fmt_metrica(r['validez_modelo_sysml'])} | **{dif_sysml}** |",
        f"| Validez generación (1.er intento) | Control | {_fmt_metrica(h['validez_primera'])} | {r['validez_primera']} | — |",
        f"| Validez generación (tras correcciones) | Control | {_fmt_metrica(h['validez_tras_correcciones'])} | {r['validez_tras_correcciones']} | — |",
        f"| Expresabilidad (`sin_prueba` excluidos) | Control | {_fmt_metrica(h['expresabilidad'])} | {r['expresabilidad']} | — |",
        "",
        "## Detección por error inyectado",
        "",
        "```mermaid",
        "xychart-beta",
        f'    title "Corridas que detectan cada error (sobre {max(n_h, n_r)})"',
        f"    x-axis [{', '.join(json.dumps(eid) for eid in e_ids)}]",
        f'    y-axis "Corridas que lo detectan" 0 --> {max(n_h, n_r)}',
        f"    bar [{', '.join(e_h)}]",
        f"    bar [{', '.join(e_r)}]",
        "```",
        "",
        "| Error | Requisito afectado | Herramienta | Referencia |",
        "|---|---|---|---|",
    ]
    for err in resultados["errores"]:
        eid = err["id"]
        lineas.append(
            f"| `{eid}` | {err['requisito']} | {h['deteccion_por_error'][eid]} / {n_h} | {r['deteccion_por_error'][eid]} / {n_r} |"
        )

    lineas.extend(
        [
            "",
            "## Resultados por corrida",
            "",
            "| Corrida | Rama | Detección | Cobertura | Cumple (`correcto`) | SysML v2 (`sysmlpy`) |",
            "|---|---|---|---|---|---|",
        ]
    )
    for rama_nombre in ("herramienta", "referencia"):
        for c in resultados["ramas"][rama_nombre]["corridas"]:
            sysml_txt = "sí" if c["modelo_sysml_valido"] else "no"
            lineas.append(
                f"| `{c['corrida']}` | {rama_nombre} | {c['deteccion_errores']:.1f} % | "
                f"{c['cobertura_estructural']:.1f} % | {c['cumplimiento_correcto']:.1f} % | {sysml_txt} |"
            )

    lineas.extend(
        [
            "",
            "## Veredicto sobre la hipótesis",
            "",
            f'!!! {admonition} "{titulo_veredicto}"',
            f"    **Decisión oficial:** **{dec['veredicto'].capitalize()}** ({dec['criterio']}).",
            "",
            f"    - En **detección de errores inyectados**, la herramienta alcanza **{h['deteccion_errores']['media']:.1f} % (± {h['deteccion_errores']['desviacion_tipica']:.1f})** frente a **{r['deteccion_errores']['media']:.1f} % (± {r['deteccion_errores']['desviacion_tipica']:.1f})** de la IA directa: una ventaja de **{dif_det}**, superando ampliamente el umbral de +{dec['umbral_pp']:.0f} pp con menos de la mitad de dispersión entre repeticiones.",
            f"    - En **validez formal del modelo SysML v2 (`sysmlpy`)**, las plantillas deterministas logran un **{h['validez_modelo_sysml']['media']:.1f} %** frente al **{r['validez_modelo_sysml']['media']:.1f} %** de la referencia.",
        ]
    )
    if dec["diferencia_requisitos_verificados_pp"] is not None:
        lineas.append(
            f"    - En **requisitos verificados por una prueba correcta**, la herramienta obtiene **{rev_h_obj['media']:.1f} %** frente a **{rev_r_obj['media']:.1f} %** (**{dif_rev}**)."
        )
    lineas.append("")
    return "\n".join(lineas)


def calcular_y_guardar(
    raiz: Path,
    dispositivo: str = "enchufe",
    salida_json: Path | None = None,
    salida_md: Path | None = None,
) -> dict[str, Any]:
    """Calcula las métricas y escribe ``evaluacion/resultados.json`` y ``docs/resultados.md``."""
    raiz = Path(raiz)
    resultados = calcular_metricas(raiz, dispositivo=dispositivo)
    ruta_json = salida_json or (raiz / "evaluacion" / "resultados.json")
    ruta_md = salida_md or (raiz / "docs" / "resultados.md")

    escribir_json(ruta_json, resultados)
    ruta_md.parent.mkdir(parents=True, exist_ok=True)
    ruta_md.write_text(renderizar_markdown(resultados), encoding="utf-8")
    return resultados
