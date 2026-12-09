"""Validación del plan y de la selección contra el esquema y los archivos reales (HU6).

Nunca escribe nada (FR-019). Junta todos los errores en un solo ErrorEsperable, uno por línea.
"""

import json
from pathlib import Path

from pydantic import ValidationError

from editorvideo import ffmpeg
from editorvideo.errores import ErrorEsperable, formatear_segundos, traducir_errores_pydantic
from editorvideo.esquemas.plan import PlanEdicion
from editorvideo.esquemas.seleccion import Seleccion
from editorvideo.perfiles import aviso_orientacion, errores_perfil, resolver_perfil
from editorvideo.proyecto import Proyecto

# Tolerancia de `hasta` frente a la duración del clip (data-model.md §2).
TOLERANCIA_DURACION_S = 0.001

_MENSAJES_JSON = {
    "Expecting value": "se esperaba un valor",
    "Expecting ',' delimiter": "falta una coma",
    "Expecting ':' delimiter": "faltan los dos puntos",
    "Expecting property name enclosed in double quotes": "se esperaba un nombre de campo entre comillas dobles",
    "Unterminated string starting at": "hay un texto sin cerrar",
    "Extra data": "sobra contenido después del final",
    "Invalid control character at": "hay un carácter de control no válido",
    "Invalid \\escape": "hay un escape «\\» no válido",
}


def leer_json(ruta: Path):
    """Lee un JSON; los errores de formato se informan en español con la línea."""
    try:
        texto = Path(ruta).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise ErrorEsperable(f"{Path(ruta).name}: no está guardado como texto UTF-8") from None
    try:
        return json.loads(texto)
    except json.JSONDecodeError as error:
        mensaje = _MENSAJES_JSON.get(error.msg, "el formato JSON no es válido")
        raise ErrorEsperable(
            f"{Path(ruta).name} línea {error.lineno}: {mensaje} (columna {error.colno})"
        ) from None


def datos_clip(proyecto: Proyecto, archivo: str) -> dict:
    """Duración, tamaño, fps y audio del clip: del análisis vigente o, si no hay, de ffprobe."""
    analisis = proyecto.analisis_vigente(archivo)
    if analisis is not None:
        return {
            "duracion_s": analisis.duracion_s,
            "ancho": analisis.ancho,
            "alto": analisis.alto,
            "fps": analisis.fps,
            "tiene_audio": analisis.tiene_audio,
        }
    return ffmpeg.sondear(proyecto.originales / archivo)


def validar_plan(
    proyecto: Proyecto,
    ruta_plan: Path,
    perfil: str | None = None,
    ancho: int | None = None,
    alto: int | None = None,
) -> tuple[PlanEdicion, list[str]]:
    """Valida el plan (y el perfil, si se indica). Devuelve el plan y los avisos."""
    errores = errores_perfil(perfil, ancho, alto) if perfil is not None else []

    try:
        datos = leer_json(ruta_plan)
    except ErrorEsperable as error:
        raise ErrorEsperable("\n".join([error.mensaje, *errores])) from None
    try:
        plan = PlanEdicion.model_validate(datos)
    except ValidationError as error:
        raise ErrorEsperable("\n".join([*traducir_errores_pydantic(error, datos), *errores])) from None

    perfil_resuelto = resolver_perfil(perfil, ancho, alto) if perfil is not None and not errores else None
    avisos: list[str] = []
    cache: dict[str, dict | None] = {}
    for indice, tramo in enumerate(plan.clips):
        prefijo = f"clips[{indice}]"
        if tramo.archivo not in cache:
            if not (proyecto.originales / tramo.archivo).is_file():
                cache[tramo.archivo] = None
            else:
                try:
                    cache[tramo.archivo] = datos_clip(proyecto, tramo.archivo)
                except ErrorEsperable as error:
                    errores.append(f"{prefijo}.archivo (clip «{tramo.archivo}»): {error.mensaje}")
                    cache[tramo.archivo] = {}
                    continue
        clip = cache[tramo.archivo]
        if clip is None:
            errores.append(f"{prefijo}.archivo: no existe el clip «{tramo.archivo}» en entrada/originales/")
            continue
        if not clip:
            continue

        campo = f"{prefijo}.hasta (clip «{tramo.archivo}»)"
        if tramo.hasta <= tramo.desde:
            errores.append(f"{campo}: debe ser mayor que desde ({formatear_segundos(tramo.desde)})")
        elif tramo.hasta > clip["duracion_s"] + TOLERANCIA_DURACION_S:
            errores.append(
                f"{campo}: {formatear_segundos(tramo.hasta)} supera la duración del clip "
                f"({formatear_segundos(clip['duracion_s'])})"
            )

        if perfil_resuelto is not None:
            aviso = aviso_orientacion(tramo.archivo, clip["ancho"], clip["alto"], perfil_resuelto)
            if aviso and aviso not in avisos:
                avisos.append(aviso)

    if errores:
        raise ErrorEsperable("\n".join(errores))
    return plan, avisos


def leer_seleccion(proyecto: Proyecto) -> Seleccion:
    if not proyecto.seleccion.is_file():
        raise ErrorEsperable("no hay selección guardada; primero elige un plan y un perfil (seleccionar)")
    datos = leer_json(proyecto.seleccion)
    try:
        return Seleccion.model_validate(datos)
    except ValidationError as error:
        lineas = [f"seleccion.json: {linea}" for linea in traducir_errores_pydantic(error, datos)]
        raise ErrorEsperable("\n".join(lineas)) from None


def ruta_plan_de(proyecto: Proyecto, plan_id: str, version: int) -> Path:
    return proyecto.planes / f"plan-{plan_id}.v{version}.json"


def validar_seleccion(proyecto: Proyecto) -> tuple[Seleccion, Path, PlanEdicion, list[str]]:
    """Valida `seleccion.json` y el plan al que apunta, con el perfil elegido."""
    seleccion = leer_seleccion(proyecto)
    ruta = ruta_plan_de(proyecto, seleccion.plan_id, seleccion.plan_version)
    if not ruta.is_file():
        raise ErrorEsperable(
            f"la selección apunta a «{ruta.name}», que no existe en trabajo/planes/"
        )
    plan, avisos = validar_plan(proyecto, ruta, seleccion.perfil, seleccion.ancho, seleccion.alto)
    if (plan.id, plan.version) != (seleccion.plan_id, seleccion.plan_version):
        raise ErrorEsperable(
            f"«{ruta.name}» contiene el plan {plan.id} v{plan.version}, no el {seleccion.plan_id} "
            f"v{seleccion.plan_version} de la selección"
        )
    return seleccion, ruta, plan, avisos


def duracion_plan(plan: PlanEdicion) -> float:
    return sum(tramo.hasta - tramo.desde for tramo in plan.clips)
