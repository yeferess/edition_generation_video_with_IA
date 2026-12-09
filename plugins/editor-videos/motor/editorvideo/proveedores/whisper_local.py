"""Transcripción local con faster-whisper, el extra «local» (research R11; data-model.md §5).

faster-whisper se importa solo al usarlo; si no está instalado, el registro avisa y el flujo
sigue sin transcripción (principio III).
"""

import os
from pathlib import Path

from editorvideo.esquemas.analisis import Palabra, Segmento, Transcripcion


def _paquete_instalado() -> bool:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False
    return True


def carpeta_modelos() -> Path | None:
    datos = os.environ.get("CLAUDE_PLUGIN_DATA")
    return Path(datos) / "modelos" if datos else None


def motivo_no_disponible() -> str | None:
    if not _paquete_instalado():
        return "falta el extra «local»"
    if carpeta_modelos() is None:
        return "falta la variable CLAUDE_PLUGIN_DATA para guardar el modelo"
    return None


class TranscriptorWhisperLocal:
    nombre = "whisper_local"

    def __init__(self, modelo: str, dispositivo: str):
        self.modelo = modelo
        self.dispositivo = dispositivo
        self._whisper = None

    def _cargar(self):
        if self._whisper is None:
            from faster_whisper import WhisperModel

            carpeta = carpeta_modelos()
            carpeta.mkdir(parents=True, exist_ok=True)
            self._whisper = WhisperModel(
                self.modelo, device=self.dispositivo, compute_type="int8", download_root=str(carpeta)
            )
        return self._whisper

    def transcribir(self, ruta, idioma: str, duracion_s: float, tiene_audio: bool) -> Transcripcion:
        if not tiene_audio:
            return Transcripcion(proveedor=self.nombre, idioma=idioma, segmentos=[])
        resultado, _ = self._cargar().transcribe(str(ruta), language=idioma, word_timestamps=True)
        segmentos = []
        for segmento in resultado:
            texto = segmento.text.strip()
            inicio, fin = max(0.0, segmento.start), min(segmento.end, duracion_s)
            if not texto or fin <= inicio:
                continue
            palabras = [
                Palabra(
                    inicio=max(0.0, p.start), fin=min(p.end, duracion_s), texto=p.word.strip(),
                    confianza=min(1.0, max(0.0, p.probability)),
                )
                for p in (segmento.words or [])
                if p.word.strip() and min(p.end, duracion_s) > max(0.0, p.start)
            ]
            segmentos.append(Segmento(inicio=inicio, fin=fin, texto=texto, palabras=palabras or None))
        return Transcripcion(proveedor=self.nombre, idioma=idioma, segmentos=segmentos)
