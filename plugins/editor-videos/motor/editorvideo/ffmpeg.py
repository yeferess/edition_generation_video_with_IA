"""Localiza y ejecuta ffmpeg y ffprobe.

Es el único módulo que ejecuta FFmpeg (principio I): los demás preparan los argumentos y los
filtros y se los pasan. Siempre con una lista de argumentos y nunca con shell (principio IV).
"""

import functools
import json
import shutil
import subprocess
from pathlib import Path

from editorvideo.errores import ErrorEsperable


def localizar(programa: str) -> str:
    ruta = shutil.which(programa)
    if ruta is None:
        raise ErrorEsperable(f"no se encontró {programa}; ejecuta la verificación del entorno")
    return ruta


def _correr(programa: str, argumentos: list, cwd: Path | None) -> subprocess.CompletedProcess:
    if isinstance(argumentos, (str, bytes)):
        raise TypeError("los argumentos deben ser una lista, no una cadena")
    comando = [localizar(programa), *(str(argumento) for argumento in argumentos)]
    return subprocess.run(
        comando,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
    )


def ejecutar(argumentos: list, cwd: Path | None = None) -> str:
    """Ejecuta ffmpeg y devuelve su stderr (ahí escribe FFmpeg las mediciones y los avisos)."""
    if isinstance(argumentos, (str, bytes)):
        raise TypeError("los argumentos deben ser una lista, no una cadena")
    resultado = _correr("ffmpeg", ["-hide_banner", "-nostdin", *argumentos], cwd)
    if resultado.returncode != 0:
        raise ErrorEsperable(
            "FFmpeg no pudo completar la operación (detalle en trabajo/registro.txt)",
            detalle=resultado.stderr[-4000:],
        )
    return resultado.stderr


@functools.lru_cache(maxsize=1)
def filtros_disponibles() -> frozenset[str]:
    """Nombres de los filtros que trae el FFmpeg instalado (`ffmpeg -filters`).

    Cada línea de la lista es «banderas nombre entradas->salidas descripción»; las de la
    leyenda del principio no tienen la flecha y se ignoran.
    """
    resultado = _correr("ffmpeg", ["-hide_banner", "-filters"], cwd=None)
    nombres = set()
    for linea in resultado.stdout.splitlines():
        partes = linea.split()
        if len(partes) >= 3 and "->" in partes[2]:
            nombres.add(partes[1])
    return frozenset(nombres)


def tiene_filtro(nombre: str) -> bool:
    return nombre in filtros_disponibles()


def _fps(flujo: dict) -> float:
    for clave in ("avg_frame_rate", "r_frame_rate"):
        numerador, _, denominador = str(flujo.get(clave, "0/0")).partition("/")
        try:
            valor = float(numerador) / float(denominador or 1)
        except (ValueError, ZeroDivisionError):
            continue
        if valor > 0:
            return valor
    return 0.0


def _rotacion(flujo: dict) -> int:
    rotacion = flujo.get("tags", {}).get("rotate")
    for dato in flujo.get("side_data_list", []):
        if "rotation" in dato:
            rotacion = dato["rotation"]
    try:
        return int(float(rotacion or 0)) % 360
    except (TypeError, ValueError):
        return 0


def sondear(ruta: Path) -> dict:
    """Duración, dimensiones, fps y presencia de audio de un clip, según ffprobe (research R4).

    Las dimensiones son las que se ven al reproducir: un video de celular grabado en vertical
    con rotación de 90° se informa como vertical.
    """
    ruta = Path(ruta)
    resultado = _correr(
        "ffprobe",
        ["-v", "error", "-show_format", "-show_streams", "-of", "json", ruta],
        cwd=None,
    )
    no_legible = ErrorEsperable(f"no se pudo leer «{ruta.name}» como video", detalle=resultado.stderr)
    if resultado.returncode != 0:
        raise no_legible
    try:
        datos = json.loads(resultado.stdout)
    except json.JSONDecodeError:
        raise no_legible from None

    flujos = datos.get("streams", [])
    video = next((f for f in flujos if f.get("codec_type") == "video"), None)
    try:
        duracion = float(datos.get("format", {}).get("duration", 0))
    except (TypeError, ValueError):
        duracion = 0.0
    if video is None or duracion <= 0:
        raise no_legible

    ancho, alto = int(video.get("width", 0)), int(video.get("height", 0))
    if _rotacion(video) in (90, 270):
        ancho, alto = alto, ancho

    return {
        "duracion_s": duracion,
        "ancho": ancho,
        "alto": alto,
        "fps": _fps(video),
        "tiene_audio": any(f.get("codec_type") == "audio" for f in flujos),
    }
