"""Análisis por clip: `trabajo/analisis/<clip>.json` (data-model.md §1)."""

from typing import Literal

from pydantic import AwareDatetime, Field, model_validator

from editorvideo.esquemas import ModeloBase

# Margen para comparar tiempos medidos por FFmpeg con la duración del clip.
TOLERANCIA_S = 0.01


class Palabra(ModeloBase):
    inicio: float = Field(ge=0)
    fin: float = Field(ge=0)
    texto: str = Field(min_length=1)
    confianza: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def _orden(self):
        if self.fin <= self.inicio:
            raise ValueError("fin debe ser mayor que inicio")
        return self


class Segmento(ModeloBase):
    inicio: float = Field(ge=0)
    fin: float = Field(ge=0)
    texto: str = Field(min_length=1)
    palabras: list[Palabra] | None = None

    @model_validator(mode="after")
    def _orden(self):
        if self.fin <= self.inicio:
            raise ValueError("fin debe ser mayor que inicio")
        return self


class Transcripcion(ModeloBase):
    proveedor: Literal["simulado", "whisper_local"]
    idioma: str = Field(min_length=1)
    segmentos: list[Segmento]


class Escena(ModeloBase):
    inicio: float = Field(ge=0)
    fin: float = Field(ge=0)

    @model_validator(mode="after")
    def _orden(self):
        if self.fin <= self.inicio:
            raise ValueError("fin debe ser mayor que inicio")
        return self


class Huella(ModeloBase):
    tamano_bytes: int = Field(ge=0)
    modificado_ns: int = Field(ge=0)


class AnalisisClip(ModeloBase):
    version_esquema: Literal[1]
    archivo: str = Field(min_length=1)
    duracion_s: float = Field(gt=0)
    fps: float = Field(gt=0)
    ancho: int = Field(gt=0)
    alto: int = Field(gt=0)
    tiene_audio: bool
    transcripcion: Transcripcion | None
    escenas: list[Escena] = Field(min_length=1)
    aviso: str | None = None
    huella: Huella
    generado_en: AwareDatetime

    @model_validator(mode="after")
    def _tiempos_dentro_del_clip(self):
        limite = self.duracion_s + TOLERANCIA_S
        if self.transcripcion:
            for segmento in self.transcripcion.segmentos:
                if segmento.fin > limite:
                    raise ValueError("un segmento de la transcripción termina después del clip")

        if abs(self.escenas[0].inicio) > TOLERANCIA_S:
            raise ValueError("la primera escena debe empezar en 0")
        for anterior, siguiente in zip(self.escenas, self.escenas[1:]):
            if abs(siguiente.inicio - anterior.fin) > TOLERANCIA_S:
                raise ValueError("las escenas deben ser consecutivas, sin huecos ni solapes")
        if abs(self.escenas[-1].fin - self.duracion_s) > TOLERANCIA_S:
            raise ValueError("la última escena debe terminar al final del clip")
        return self
