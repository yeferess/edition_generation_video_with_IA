"""Previsualización rápida de baja resolución de un plan (HU7; research R8; FR-020).

Usa la misma composición que el render final (`renderizar.componer`), con el lado largo a
540 px, `ultrafast` y el volumen normalizado en una sola pasada. No es una entrega: se
sobrescribe sin preguntar.
"""

import os
import shutil
import tempfile
from pathlib import Path

from editorvideo import ffmpeg
from editorvideo.configuracion import loudness_objetivo
from editorvideo.errores import ErrorEsperable
from editorvideo.perfiles import MODO_PREDETERMINADO, PERFIL_PREDETERMINADO, resolver_perfil
from editorvideo.proyecto import Proyecto
from editorvideo.renderizar import PICO_MAXIMO_DB, RANGO_LRA, avisos_transcripcion, componer
from editorvideo.validar import leer_seleccion, validar_plan


def _perfil_por_defecto(proyecto: Proyecto, plan_id: str, version: int):
    """El de la selección guardada si es de este plan; si no, instagram_reel con rellenar."""
    try:
        seleccion = leer_seleccion(proyecto)
    except ErrorEsperable:
        seleccion = None
    if seleccion is not None and (seleccion.plan_id, seleccion.plan_version) == (plan_id, version):
        return seleccion.perfil, seleccion.ancho, seleccion.alto, seleccion.modo_encuadre
    return PERFIL_PREDETERMINADO, None, None, MODO_PREDETERMINADO


def previsualizar(
    proyecto: Proyecto,
    plan_argumento: str,
    perfil: str | None = None,
    ancho: int | None = None,
    alto: int | None = None,
    modo: str | None = None,
) -> tuple[Path, dict, list[str]]:
    ruta = proyecto.resolver_plan(plan_argumento)
    if perfil is None:
        # Primero el esquema (sin perfil) para conocer id y versión del plan.
        plan, _ = validar_plan(proyecto, ruta)
        perfil, ancho, alto, modo_guardado = _perfil_por_defecto(proyecto, plan.id, plan.version)
        modo = modo or modo_guardado
    plan, avisos = validar_plan(proyecto, ruta, perfil, ancho, alto)  # principio II
    modo = modo or MODO_PREDETERMINADO
    perfil_resuelto = resolver_perfil(perfil, ancho, alto)
    objetivo = loudness_objetivo(proyecto.espacio)
    destino = proyecto.propuestas / f"plan-{plan.id}.mp4"

    proyecto.temporal.mkdir(parents=True, exist_ok=True)
    carpeta = Path(tempfile.mkdtemp(prefix="previsualizacion-", dir=proyecto.temporal))
    try:
        try:
            composicion = componer(proyecto, plan, perfil_resuelto, modo, "previsualizacion", carpeta)
            avisos += avisos_transcripcion(composicion, "la previsualización")
            parcial = carpeta / "previsualizacion.mp4"
            ffmpeg.ejecutar(
                [
                    *composicion.entradas,
                    "-filter_complex",
                    f"{composicion.filtro};[acat]loudnorm=I={objetivo}:TP={PICO_MAXIMO_DB}:LRA={RANGO_LRA},"
                    f"aresample={perfil_resuelto.audio_hz}[a]",
                    "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
                    "-pix_fmt", perfil_resuelto.pix_fmt, "-r", str(perfil_resuelto.fps),
                    "-c:a", "aac", "-b:a", "128k", "-ar", str(perfil_resuelto.audio_hz), "-ac", "2",
                    "-movflags", "+faststart",
                    "-y", parcial,
                ],
                cwd=carpeta,
            )
        except ErrorEsperable as error:
            if error.detalle is None:
                raise
            raise ErrorEsperable(
                "no se pudo crear la previsualización (detalle en trabajo/registro.txt)", detalle=error.detalle
            ) from None
        proyecto.propuestas.mkdir(parents=True, exist_ok=True)
        os.replace(parcial, destino)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)

    return destino, ffmpeg.sondear(destino), avisos
