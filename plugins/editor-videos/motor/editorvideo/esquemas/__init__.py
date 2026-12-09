"""Esquemas Pydantic de los documentos del motor (data-model.md)."""

from pydantic import BaseModel, ConfigDict

VERSION_ESQUEMA = 1

# Identificador de plan: minúsculas y dígitos, 1–20 caracteres (data-model.md §2 PlanEdicion.id).
PATRON_ID_PLAN = r"^[a-z0-9]{1,20}$"


class ModeloBase(BaseModel):
    """Todo documento rechaza campos desconocidos: un error nombra el campo."""

    model_config = ConfigDict(extra="forbid")
