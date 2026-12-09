"""Plan de edición: `trabajo/planes/plan-<id>.v<n>.json` (data-model.md §2).

Aquí van solo las reglas del esquema. `hasta > desde` y las comprobaciones contra los archivos
reales (existencia, duración) las hace `validar.py`.
"""

from pathlib import PurePath
from typing import Literal

from pydantic import Field, field_validator, model_validator

from editorvideo.esquemas import PATRON_ID_PLAN, ModeloBase


class TramoClip(ModeloBase):
    archivo: str = Field(min_length=1)
    desde: float = Field(ge=0)
    hasta: float
    origen: Literal["sugerido", "manual"] = "manual"
    nota: str | None = None

    @field_validator("archivo")
    @classmethod
    def _relativo_a_originales(cls, valor: str) -> str:
        ruta = PurePath(valor.replace("\\", "/"))
        if ruta.is_absolute() or ".." in ruta.parts or valor.startswith(("/", "\\")) or ":" in valor:
            raise ValueError("debe ser una ruta relativa a entrada/originales/, sin «..»")
        return valor


class Subtitulos(ModeloBase):
    activado: bool = False
    modo: Literal["frase"] = "frase"


class PlanEdicion(ModeloBase):
    version_esquema: Literal[1]
    id: str = Field(pattern=PATRON_ID_PLAN)
    version: int = Field(ge=1)
    basado_en: int | None = Field(default=None, ge=1)
    titulo: str = Field(min_length=1)
    enfoque: str | None = None
    justificacion: str | None = None
    duracion_objetivo_s: float | None = Field(default=None, gt=0)
    clips: list[TramoClip] = Field(min_length=1)
    subtitulos: Subtitulos = Field(default_factory=Subtitulos)
    renderizador: Literal["ffmpeg"] = "ffmpeg"

    @model_validator(mode="after")
    def _basado_en_version_anterior(self):
        if self.basado_en is not None and self.basado_en >= self.version:
            raise ValueError("basado_en debe ser una versión anterior a version (null en la versión 1)")
        return self
