"""Configuración del plugin (perfiles, modelos) y de la empresa (data-model.md §4–§6)."""

import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, ValidationError

from editorvideo.errores import ErrorEsperable, traducir_errores_pydantic
from editorvideo.esquemas import ModeloBase
from editorvideo.esquemas.perfiles import PerfilExportacion

LOUDNESS_PREDETERMINADO = -14.0


class ConfiguracionTranscripcion(ModeloBase):
    proveedor: Literal["whisper_local", "simulado"]
    modelo: str = Field(min_length=1)
    dispositivo: str = Field(min_length=1)
    idioma: str = Field(min_length=1)


class ConfiguracionModelos(ModeloBase):
    transcripcion: ConfiguracionTranscripcion


class _Empresa(ModeloBase):
    # De empresa.yaml la feature 1 solo lee esta clave; las demás se ignoran.
    model_config = {"extra": "ignore"}
    loudness_objetivo_lufs: float = LOUDNESS_PREDETERMINADO


def raiz_plugin() -> Path:
    """Carpeta raíz del plugin, la que contiene `config/`.

    En orden:
    1. la variable `EDITORVIDEO_RAIZ_PLUGIN`;
    2. `_raiz_plugin.txt` junto a este archivo, que escribe `scripts/instalar.py` al instalar
       el motor en el venv de la carpeta de datos;
    3. la ubicación del código: `motor/editorvideo/` está dos niveles por debajo de la raíz.
    """
    aqui = Path(__file__).resolve().parent
    variable = os.environ.get("EDITORVIDEO_RAIZ_PLUGIN")
    guardada = aqui / "_raiz_plugin.txt"
    if variable:
        raiz = Path(variable)
    elif guardada.is_file():
        raiz = Path(guardada.read_text(encoding="utf-8").strip())
    else:
        raiz = aqui.parents[1]
    if not (raiz / "config" / "perfiles-exportacion.yaml").is_file():
        raise ErrorEsperable(f"no se encontró la configuración del plugin en «{raiz / 'config'}»")
    return raiz


def _leer_yaml(ruta: Path):
    try:
        with open(ruta, encoding="utf-8") as archivo:
            return yaml.safe_load(archivo)
    except yaml.YAMLError as error:
        raise ErrorEsperable(f"«{ruta.name}» no es un YAML válido", detalle=str(error)) from None


def _validar(modelo, datos, ruta: Path):
    try:
        return modelo.model_validate(datos if datos is not None else {})
    except ValidationError as error:
        lineas = "; ".join(traducir_errores_pydantic(error, datos))
        raise ErrorEsperable(f"«{ruta.name}» no es válido: {lineas}") from None


def cargar_perfiles(raiz: Path | None = None) -> dict[str, PerfilExportacion]:
    ruta = (raiz or raiz_plugin()) / "config" / "perfiles-exportacion.yaml"
    datos = _leer_yaml(ruta) or {}
    perfiles = datos.get("perfiles") if isinstance(datos, dict) else None
    if not isinstance(perfiles, dict) or not perfiles:
        raise ErrorEsperable(f"«{ruta.name}» no define ningún perfil")
    return {nombre: _validar(PerfilExportacion, valores, ruta) for nombre, valores in perfiles.items()}


def cargar_modelos(raiz: Path | None = None) -> ConfiguracionModelos:
    ruta = (raiz or raiz_plugin()) / "config" / "modelos.yaml"
    return _validar(ConfiguracionModelos, _leer_yaml(ruta), ruta)


def loudness_objetivo(espacio: Path) -> float:
    """`loudness_objetivo_lufs` de `<espacio>/config/empresa.yaml`, o −14 si no está."""
    ruta = Path(espacio) / "config" / "empresa.yaml"
    if not ruta.is_file():
        return LOUDNESS_PREDETERMINADO
    return _validar(_Empresa, _leer_yaml(ruta), ruta).loudness_objetivo_lufs
