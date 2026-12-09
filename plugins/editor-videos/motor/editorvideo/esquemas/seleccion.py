"""Selección de plan y perfil: `trabajo/seleccion.json` (data-model.md §3).

Que el perfil exista en `perfiles-exportacion.yaml` lo comprueba `perfiles.resolver_perfil`,
porque el esquema no conoce la configuración.
"""

from typing import Literal

from pydantic import AwareDatetime, Field, ValidationInfo, field_validator

from editorvideo.esquemas import PATRON_ID_PLAN, ModeloBase

PERFIL_PERSONALIZADO = "personalizado"


def comprobar_dimension(nombre: str, valor: int | None, perfil: str | None) -> int | None:
    """Regla común a la selección y a los argumentos --ancho/--alto de la CLI."""
    if perfil == PERFIL_PERSONALIZADO:
        if valor is None:
            raise ValueError("es obligatorio con el perfil personalizado")
        if valor <= 0 or valor % 2:
            raise ValueError(f"{valor} debe ser par y mayor que 0")
    elif valor is not None:
        raise ValueError("solo se acepta con el perfil personalizado")
    return valor


class Seleccion(ModeloBase):
    version_esquema: Literal[1]
    plan_id: str = Field(pattern=PATRON_ID_PLAN)
    plan_version: int = Field(ge=1)
    perfil: str = Field(min_length=1)
    ancho: int | None = Field(default=None, validate_default=True)
    alto: int | None = Field(default=None, validate_default=True)
    modo_encuadre: Literal["recortar", "rellenar"] = "rellenar"
    elegido_en: AwareDatetime

    @field_validator("ancho", "alto")
    @classmethod
    def _dimension(cls, valor: int | None, info: ValidationInfo) -> int | None:
        return comprobar_dimension(info.field_name, valor, info.data.get("perfil"))
