"""Material de prueba sintético y determinista (HU4; research R10; contracts/generar-prueba.md).

Con la misma versión de FFmpeg, dos ejecuciones dan archivos idénticos byte a byte.
"""

import json
from pathlib import Path

from editorvideo import ffmpeg
from editorvideo.errores import ErrorEsperable
from editorvideo.proyecto import Proyecto

FPS = 30
AUDIO_HZ = 48000

# Banderas para que la salida sea idéntica en cada ejecución (FR-010).
DETERMINISTA = [
    "-fflags", "+bitexact",
    "-flags:v", "+bitexact",
    "-flags:a", "+bitexact",
    "-map_metadata", "-1",
    "-threads", "1",
]
CODIFICACION_VIDEO = ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]
CODIFICACION_AUDIO = ["-c:a", "aac", "-b:a", "128k", "-ar", str(AUDIO_HZ), "-ac", "2"]

SOLICITUD = (
    "Quiero un video corto para Instagram con lo mejor del material.\n"
    "Que empiece con la escena principal, siga con la toma vertical y cierre con la toma sin sonido.\n"
    "Agrega subtítulos para quienes lo vean sin audio.\n"
)

PLAN = {
    "version_esquema": 1,
    "id": "a",
    "version": 1,
    "basado_en": None,
    "titulo": "Plan de prueba",
    "enfoque": "Recorrido por los tres clips de prueba.",
    "justificacion": "Material sintético para comprobar el motor de punta a punta.",
    "duracion_objetivo_s": 10,
    "clips": [
        {"archivo": "escena.mp4", "desde": 1.0, "hasta": 6.0, "origen": "manual", "nota": "Incluye el cambio de escena en 4,0 s."},
        {"archivo": "vertical.mp4", "desde": 0.0, "hasta": 3.0, "origen": "manual", "nota": "Toma vertical."},
        {"archivo": "mudo.mp4", "desde": 0.0, "hasta": 2.0, "origen": "manual", "nota": "Clip sin audio."},
    ],
    "subtitulos": {"activado": True, "modo": "frase"},
    "renderizador": "ffmpeg",
}


def _lavfi(fuente: str) -> list[str]:
    return ["-f", "lavfi", "-i", fuente]


def _escena(destino: Path) -> list:
    """1280x720, 7 s: testsrc (0–4 s) y luego smptebars (4–7 s); corte en 4,0 s; tono de 440 Hz."""
    return [
        *_lavfi(f"testsrc=size=1280x720:rate={FPS}:duration=4"),
        *_lavfi(f"smptebars=size=1280x720:rate={FPS}:duration=3"),
        *_lavfi(f"sine=frequency=440:sample_rate={AUDIO_HZ}:duration=7"),
        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
        "-map", "[v]", "-map", "2:a",
        *CODIFICACION_VIDEO, *CODIFICACION_AUDIO, "-t", "7",
        *DETERMINISTA, "-y", destino,
    ]


def _vertical(destino: Path) -> list:
    """720x1280, 5 s, testsrc2; tono de 660 Hz."""
    return [
        *_lavfi(f"testsrc2=size=720x1280:rate={FPS}:duration=5"),
        *_lavfi(f"sine=frequency=660:sample_rate={AUDIO_HZ}:duration=5"),
        "-map", "0:v", "-map", "1:a",
        *CODIFICACION_VIDEO, *CODIFICACION_AUDIO, "-t", "5",
        *DETERMINISTA, "-y", destino,
    ]


def _mudo(destino: Path) -> list:
    """1280x720, 3 s, fondo de color con testsrc encima; sin flujo de audio."""
    return [
        *_lavfi(f"color=c=0x1f4e79:size=1280x720:rate={FPS}:duration=3"),
        *_lavfi(f"testsrc=size=640x360:rate={FPS}:duration=3"),
        "-filter_complex", "[0:v][1:v]overlay=x=320:y=180:shortest=1[v]",
        "-map", "[v]", "-an",
        *CODIFICACION_VIDEO, "-t", "3",
        *DETERMINISTA, "-y", destino,
    ]


CLIPS = {"escena.mp4": _escena, "vertical.mp4": _vertical, "mudo.mp4": _mudo}


def _escribir_texto(ruta: Path, texto: str) -> None:
    # newline="\n": mismos bytes en Windows, macOS y Linux.
    with open(ruta, "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write(texto)


def _conflictos(proyecto: Proyecto) -> list[str]:
    """Archivos de la tabla del contrato que ya existen, con su ruta relativa al proyecto."""
    existentes = [f"«{nombre}» en entrada/originales/" for nombre in CLIPS if (proyecto.originales / nombre).exists()]
    # El solicitud.txt vacío que deja crear-proyecto es solo un marcador: no cuenta.
    if proyecto.solicitud.exists() and proyecto.solicitud.stat().st_size > 0:
        existentes.append("«solicitud.txt» en entrada/")
    if (proyecto.planes / "plan-a.v1.json").exists():
        existentes.append("«plan-a.v1.json» en trabajo/planes/")
    return existentes


def generar(ruta, sobrescribir: bool = False) -> Proyecto:
    proyecto = Proyecto(ruta)
    # Todo lo que puede fallar se comprueba antes de escribir nada.
    ffmpeg.localizar("ffmpeg")
    if proyecto.raiz.exists() and not proyecto.raiz.is_dir():
        raise ErrorEsperable(f"«{proyecto.raiz}» es un archivo, no una carpeta")
    if not sobrescribir:
        conflictos = _conflictos(proyecto)
        if conflictos:
            raise ErrorEsperable(
                f"ya existe {conflictos[0]}; usa --sobrescribir para regenerar el material de prueba"
            )

    proyecto.crear()
    for nombre, argumentos in CLIPS.items():
        ffmpeg.ejecutar(argumentos(proyecto.originales / nombre))
    _escribir_texto(proyecto.solicitud, SOLICITUD)
    proyecto.planes.mkdir(parents=True, exist_ok=True)
    _escribir_texto(proyecto.planes / "plan-a.v1.json", json.dumps(PLAN, ensure_ascii=False, indent=2) + "\n")
    return proyecto
