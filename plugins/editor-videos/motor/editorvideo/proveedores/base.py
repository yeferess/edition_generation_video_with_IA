"""Interfaz de los transcriptores (research R11).

Es la única interfaz de proveedores de la feature 1 (principio XIII): las demás se crean cuando
una feature las use.
"""

from pathlib import Path
from typing import Protocol

from editorvideo.esquemas.analisis import Transcripcion


class Transcriptor(Protocol):
    nombre: str

    def transcribir(self, ruta: Path, idioma: str, duracion_s: float, tiene_audio: bool) -> Transcripcion:
        """Frases con tiempos dentro de [0, duracion_s]; sin audio, una lista vacía."""
        ...
