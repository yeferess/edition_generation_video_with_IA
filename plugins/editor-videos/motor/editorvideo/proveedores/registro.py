"""Elige el transcriptor: `--transcriptor` y luego `modelos.yaml` (research R11)."""

from editorvideo.configuracion import cargar_modelos
from editorvideo.errores import ErrorEsperable
from editorvideo.proveedores import whisper_local
from editorvideo.proveedores.simulado import TranscriptorSimulado

PROVEEDORES = ("simulado", "whisper_local")


def elegir(argumento: str | None):
    """Devuelve (transcriptor, None), o (None, aviso en español) si no está disponible."""
    configuracion = cargar_modelos().transcripcion
    proveedor = argumento or configuracion.proveedor
    if proveedor not in PROVEEDORES:
        raise ErrorEsperable(f"transcriptor «{proveedor}» desconocido; disponibles: {', '.join(PROVEEDORES)}")
    if proveedor == "simulado":
        return TranscriptorSimulado(), None
    motivo = whisper_local.motivo_no_disponible()
    if motivo:
        return None, f"no hay transcriptor disponible ({motivo}); se sigue sin transcripción ni subtítulos"
    return whisper_local.TranscriptorWhisperLocal(configuracion.modelo, configuracion.dispositivo), None


def idioma() -> str:
    return cargar_modelos().transcripcion.idioma
