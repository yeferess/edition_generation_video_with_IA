"""Perfil de exportación (data-model.md §4)."""

from typing import Literal

from pydantic import Field, model_validator

from editorvideo.esquemas import ModeloBase


class PerfilExportacion(ModeloBase):
    # Nulos solo en `personalizado`: ahí el tamaño viene de la selección.
    ancho: int | None = Field(default=None, gt=0)
    alto: int | None = Field(default=None, gt=0)
    fps: int = Field(gt=0)
    codec_video: Literal["h264"]
    pix_fmt: Literal["yuv420p"]
    codec_audio: Literal["aac"]
    audio_kbps: int = Field(gt=0)
    audio_hz: int = Field(gt=0)
    faststart: bool

    @model_validator(mode="after")
    def _dimensiones(self):
        if (self.ancho is None) != (self.alto is None):
            raise ValueError("ancho y alto van juntos: los dos con valor o los dos nulos")
        for nombre in ("ancho", "alto"):
            valor = getattr(self, nombre)
            if valor is not None and valor % 2:
                raise ValueError(f"{nombre}: {valor} debe ser par")
        return self
