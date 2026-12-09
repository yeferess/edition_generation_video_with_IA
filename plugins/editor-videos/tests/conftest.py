"""Utilidades compartidas por todas las pruebas del plugin editor-videos."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ_PLUGIN = Path(__file__).resolve().parents[1]
MOTOR = RAIZ_PLUGIN / "motor"

if str(MOTOR) not in sys.path:
    sys.path.insert(0, str(MOTOR))


def hay_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def pytest_runtest_setup(item):
    if item.get_closest_marker("requiere_ffmpeg") and not hay_ffmpeg():
        pytest.skip("ffmpeg o ffprobe no están en el PATH")


@pytest.fixture(scope="session")
def raiz_acentos(tmp_path_factory) -> Path:
    """Carpeta de proyecto con espacios y acentos, compartida por toda la sesión."""
    raiz = tmp_path_factory.mktemp("sesion") / "Mis Videos" / "Proyecto Ñandú"
    raiz.mkdir(parents=True)
    return raiz


@pytest.fixture(scope="session")
def proyecto_prueba(raiz_acentos) -> Path:
    """Material de prueba generado una sola vez (HU4) en `Mis Videos/Proyecto Ñandú`.

    Es de solo lectura: las pruebas que necesiten modificarlo lo copian a `tmp_path`.
    """
    if not hay_ffmpeg():
        pytest.skip("ffmpeg o ffprobe no están en el PATH")
    resultado = subprocess.run(
        [sys.executable, "-m", "editorvideo", "generar-prueba", str(raiz_acentos)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_entorno_cli(None),
        timeout=600,
    )
    assert resultado.returncode == 0, resultado.stderr
    return raiz_acentos


@pytest.fixture
def proyecto_copia(proyecto_prueba, tmp_path) -> Path:
    """Copia modificable de `proyecto_prueba`, en una ruta con espacios y acentos.

    `copy2` conserva tamaño y fecha de modificación, así que los análisis siguen vigentes.
    """
    destino = tmp_path / "Copia Ñandú" / "proyectos" / "Proyecto Ñandú"
    shutil.copytree(proyecto_prueba, destino)
    return destino


def _entorno_cli(env: dict | None) -> dict:
    entorno = dict(os.environ)
    rutas = [str(MOTOR)]
    if entorno.get("PYTHONPATH"):
        rutas.append(entorno["PYTHONPATH"])
    entorno["PYTHONPATH"] = os.pathsep.join(rutas)
    entorno["PYTHONUTF8"] = "1"
    entorno["PYTHONIOENCODING"] = "utf-8"
    if env:
        entorno.update(env)
    return entorno


@pytest.fixture
def ejecutar_cli():
    """Ejecuta `python -m editorvideo <args>` y devuelve el CompletedProcess."""

    def ejecutar(*args, env: dict | None = None, cwd: Path | None = None):
        return subprocess.run(
            [sys.executable, "-m", "editorvideo", *map(str, args)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=_entorno_cli(env),
            cwd=cwd,
            timeout=600,
        )

    return ejecutar


@pytest.fixture
def sondear():
    """Devuelve el JSON de ffprobe (formato y flujos) de un archivo."""

    def sondear_archivo(ruta: Path) -> dict:
        salida = subprocess.run(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(ruta)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return json.loads(salida.stdout)

    return sondear_archivo
