"""Detección de escenas con el filtro scdet de FFmpeg (research R3)."""

import re
from pathlib import Path

from editorvideo import ffmpeg
from editorvideo.esquemas.analisis import Escena

UMBRAL = 10
# Cortes a menos de esto del inicio o del final no crean una escena nueva.
MARGEN_S = 0.05


def argumentos_scdet(ruta: Path) -> list:
    return ["-i", ruta, "-map", "0:v:0", "-vf", f"scdet=threshold={UMBRAL},metadata=print", "-an", "-f", "null", "-"]


def cortes(stderr: str) -> list[float]:
    valores = {round(float(v), 3) for v in re.findall(r"lavfi\.scd\.time[=:]\s*([0-9.]+)", stderr)}
    return sorted(valores)


def detectar(ruta: Path, duracion_s: float) -> list[Escena]:
    """Escenas consecutivas que cubren [0, duracion_s]."""
    internos = [c for c in cortes(ffmpeg.ejecutar(argumentos_scdet(ruta))) if MARGEN_S < c < duracion_s - MARGEN_S]
    limites = [0.0, *internos, duracion_s]
    return [Escena(inicio=a, fin=b) for a, b in zip(limites, limites[1:])]
