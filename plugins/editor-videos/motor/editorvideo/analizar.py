"""Análisis del material: un JSON por clip en `trabajo/analisis/` (HU5; data-model.md §1).

No repite el trabajo si el clip no cambió (research R5). Nunca modifica `entrada/`.
"""

from datetime import datetime, timezone
from typing import Callable

from editorvideo import escenas, ffmpeg
from editorvideo.errores import ErrorEsperable
from editorvideo.esquemas.analisis import AnalisisClip, Huella
from editorvideo.proveedores import registro
from editorvideo.proyecto import Proyecto

EXTENSIONES_VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".m2ts", ".3gp", ".wmv", ".mpg", ".mpeg"}


def clips(proyecto: Proyecto) -> list[str]:
    """Videos de `entrada/originales/` (también en subcarpetas), relativos y con «/»."""
    if not proyecto.originales.is_dir():
        return []
    return sorted(
        ruta.relative_to(proyecto.originales).as_posix()
        for ruta in proyecto.originales.rglob("*")
        if ruta.is_file() and ruta.suffix.lower() in EXTENSIONES_VIDEO
    )


def analizar_clip(proyecto: Proyecto, archivo: str, transcriptor, idioma: str, aviso: str | None) -> AnalisisClip:
    ruta = proyecto.originales / archivo
    estado = ruta.stat()
    datos = ffmpeg.sondear(ruta)
    transcripcion = (
        transcriptor.transcribir(ruta, idioma, datos["duracion_s"], datos["tiene_audio"]) if transcriptor else None
    )
    return AnalisisClip(
        version_esquema=1,
        archivo=archivo,
        duracion_s=datos["duracion_s"],
        fps=datos["fps"],
        ancho=datos["ancho"],
        alto=datos["alto"],
        tiene_audio=datos["tiene_audio"],
        transcripcion=transcripcion,
        escenas=escenas.detectar(ruta, datos["duracion_s"]),
        aviso=None if transcriptor else aviso,
        huella=Huella(tamano_bytes=estado.st_size, modificado_ns=estado.st_mtime_ns),
        generado_en=datetime.now(timezone.utc),
    )


def analizar(
    proyecto: Proyecto,
    transcriptor_argumento: str | None = None,
    forzar: bool = False,
    informar: Callable[[str], None] = print,
) -> None:
    lista = clips(proyecto)
    if not lista:
        raise ErrorEsperable("no hay videos en entrada/originales/")

    pendientes = [a for a in lista if forzar or proyecto.analisis_vigente(a) is None]
    transcriptor, aviso = (registro.elegir(transcriptor_argumento) if pendientes else (None, None))
    idioma = registro.idioma() if pendientes else "es"
    if aviso:
        informar(f"Aviso: {aviso}")

    errores = []
    for archivo in lista:
        if archivo not in pendientes:
            informar(f"Sin cambios: {archivo}")
            continue
        try:
            analisis = analizar_clip(proyecto, archivo, transcriptor, idioma, aviso)
        except ErrorEsperable as error:
            errores.append(error.mensaje)  # los demás clips se analizan igual
            continue
        destino = proyecto.ruta_analisis(archivo)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(analisis.model_dump_json(indent=2) + "\n", encoding="utf-8")
        cantidad = len(analisis.escenas)
        duracion = f"{analisis.duracion_s:.2f}".replace(".", ",")
        informar(f"Analizado: {archivo} ({duracion} s, {cantidad} escena{'s' if cantidad != 1 else ''})")
    if errores:
        raise ErrorEsperable("\n".join(errores))
