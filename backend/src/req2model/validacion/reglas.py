"""Reglas de coherencia semántica sobre una descripción válida frente al schema. **Sin IA.**"""

from __future__ import annotations

from typing import Any

from .schema import Error, puntero

_APARTADOS_CON_ID = ("partes", "temas", "mensajes", "estados", "requisitos", "verificaciones")


def _error(ruta: str, codigo: str, mensaje: str) -> Error:
    return {"ruta": ruta, "codigo": codigo, "mensaje": mensaje}


def _regla_ids_unicos(descripcion: dict[str, Any]) -> list[Error]:
    errores: list[Error] = []
    for apartado in _APARTADOS_CON_ID:
        vistos: set[str] = set()
        for idx, item in enumerate(descripcion.get(apartado, [])):
            identificador = item.get("id")
            if identificador in vistos:
                errores.append(
                    _error(
                        puntero([apartado, idx, "id"]),
                        "id_duplicado",
                        f"El identificador {identificador!r} está duplicado en {apartado}.",
                    )
                )
            elif identificador is not None:
                vistos.add(identificador)
    return errores


def _regla_referencias_requisitos(descripcion: dict[str, Any]) -> list[Error]:
    errores: list[Error] = []
    partes = {p["id"] for p in descripcion.get("partes", [])}
    requisitos = descripcion.get("requisitos", [])
    verificaciones = descripcion.get("verificaciones", [])
    ids_requisitos = {r["id"] for r in requisitos}

    verificados: set[str] = set()
    for idx, ver in enumerate(verificaciones):
        req_id = ver.get("verifica")
        if req_id not in ids_requisitos:
            errores.append(
                _error(
                    puntero(["verificaciones", idx, "verifica"]),
                    "requisito_no_declarado",
                    f"La verificación {ver.get('id')!r} referencia el requisito {req_id!r}, que no existe en requisitos.",
                )
            )
        else:
            verificados.add(req_id)

    for idx, req in enumerate(requisitos):
        parte = req.get("parte")
        if parte is not None and parte not in partes:
            errores.append(
                _error(
                    puntero(["requisitos", idx, "parte"]),
                    "parte_no_declarada",
                    f"El requisito {req['id']} referencia la parte {parte!r}, que no está declarada en partes.",
                )
            )
        tiene_marca = "sin_prueba" in req
        tiene_verificacion = req["id"] in verificados
        if tiene_marca and tiene_verificacion:
            errores.append(
                _error(
                    puntero(["requisitos", idx]),
                    "sin_prueba_con_verificacion",
                    f"El requisito {req['id']} está marcado sin_prueba pero tiene verificaciones asociadas.",
                )
            )
        elif not tiene_marca and not tiene_verificacion:
            errores.append(
                _error(
                    puntero(["requisitos", idx]),
                    "requisito_sin_verificacion",
                    f"El requisito {req['id']} no tiene verificaciones ni marca sin_prueba.",
                )
            )
    return errores


def _comprobar_tema(tema: str | None, temas_declarados: set[str], ruta: str) -> list[Error]:
    if tema is not None and tema not in temas_declarados:
        return [
            _error(
                ruta,
                "tema_no_declarado",
                f"El tema {tema!r} no está declarado en temas.",
            )
        ]
    return []


def _regla_temas_y_pasos(descripcion: dict[str, Any]) -> list[Error]:
    errores: list[Error] = []
    temas_declarados = {t["tema"] for t in descripcion.get("temas", [])}
    estados_declarados = {e["id"] for e in descripcion.get("estados", [])}

    for idx, mensaje in enumerate(descripcion.get("mensajes", [])):
        errores.extend(
            _comprobar_tema(mensaje.get("tema"), temas_declarados, puntero(["mensajes", idx, "tema"]))
        )

    for idx_ver, ver in enumerate(descripcion.get("verificaciones", [])):
        esperados_en_verificacion: set[str] = set()
        for idx_paso, paso in enumerate(ver.get("pasos", [])):
            ruta_paso = ["verificaciones", idx_ver, "pasos", idx_paso]
            tipo = paso.get("tipo")

            if tipo == "estado_previo":
                if idx_paso > 0:
                    errores.append(
                        _error(
                            puntero(ruta_paso),
                            "estado_previo_posicion",
                            "El paso 'estado_previo' solo puede aparecer como primer paso de la verificación.",
                        )
                    )
                estado = paso.get("estado")
                if estado not in estados_declarados:
                    errores.append(
                        _error(
                            puntero([*ruta_paso, "estado"]),
                            "estado_no_declarado",
                            f"El estado {estado!r} no está declarado en estados.",
                        )
                    )
                for idx_sub, subpaso in enumerate(paso.get("pasos", [])):
                    errores.extend(
                        _comprobar_tema(
                            subpaso.get("tema"),
                            temas_declarados,
                            puntero([*ruta_paso, "pasos", idx_sub, "tema"]),
                        )
                    )
                    if subpaso.get("tipo") == "esperar_mensaje" and "tema" in subpaso:
                        esperados_en_verificacion.add(subpaso["tema"])
                continue

            errores.extend(
                _comprobar_tema(paso.get("tema"), temas_declarados, puntero([*ruta_paso, "tema"]))
            )
            if tipo == "esperar_mensaje" and "tema" in paso:
                esperados_en_verificacion.add(paso["tema"])
            elif tipo == "comparar_contenido":
                tema = paso.get("tema")
                if tema not in esperados_en_verificacion:
                    errores.append(
                        _error(
                            puntero(ruta_paso),
                            "comparacion_sin_mensaje",
                            f"El paso 'comparar_contenido' sobre {tema!r} debe ir precedido por un 'esperar_mensaje' del mismo tema.",
                        )
                    )

    return errores


def validar_reglas(descripcion: dict[str, Any]) -> list[Error]:
    """Ejecuta todas las reglas de coherencia y devuelve los errores ordenados."""
    errores: list[Error] = []
    errores.extend(_regla_ids_unicos(descripcion))
    errores.extend(_regla_referencias_requisitos(descripcion))
    errores.extend(_regla_temas_y_pasos(descripcion))
    errores.sort(key=lambda e: (e["ruta"], e["codigo"], e["mensaje"]))
    return errores
