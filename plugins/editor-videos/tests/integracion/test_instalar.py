"""Instalación idempotente del entorno del plugin (contracts/instalar.md; HU2; research R12)."""

import json
import os
import subprocess
import sys

import pytest

from conftest import RAIZ_PLUGIN

SCRIPT = RAIZ_PLUGIN / "scripts" / "instalar.py"
ESTADO = {}


def ejecutar(*args, env=None):
    entorno = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_DATA"}
    entorno.update(env or {})
    return subprocess.run(
        [sys.executable, "-I", "-S", str(SCRIPT), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno, timeout=900,
    )


def python_del_venv(datos):
    carpeta = datos / "venv"
    return carpeta / "Scripts" / "python.exe" if os.name == "nt" else carpeta / "bin" / "python"


def _foto_plugin():
    """Rutas y fechas de la carpeta del plugin (sin los cachés de Python de las pruebas)."""
    return {
        r: r.stat().st_mtime_ns
        for r in RAIZ_PLUGIN.rglob("*")
        if not {"__pycache__", ".pytest_cache"} & set(r.relative_to(RAIZ_PLUGIN).parts)
    }


@pytest.fixture(scope="module")
def instalado(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("instalar")
    datos = raiz / "datos del plugin ñ"
    cache = raiz / "cache pip"
    cache.mkdir()
    antes = _foto_plugin()
    resultado = ejecutar("--datos", datos, env={"PIP_CACHE_DIR": str(cache)})
    ESTADO['plugin_intacto'] = _foto_plugin() == antes
    return datos, cache, resultado


@pytest.mark.red
def test_no_escribe_en_la_carpeta_del_plugin(instalado):
    """RNF-003: en Cowork la carpeta del plugin puede ser de solo lectura."""
    assert ESTADO['plugin_intacto']


@pytest.mark.red
def test_primera_instalacion(instalado):
    datos, _, resultado = instalado

    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert f"Entorno instalado en {datos}" in resultado.stdout
    assert python_del_venv(datos).is_file()
    registro = json.loads((datos / "instalacion.json").read_text(encoding="utf-8"))
    assert registro["extras"] == []
    assert len(registro["hash_pyproject"]) == 64


@pytest.mark.red
def test_el_motor_funciona_desde_el_venv(instalado, tmp_path):
    datos, _, _ = instalado

    resultado = subprocess.run(
        [str(python_del_venv(datos)), "-m", "editorvideo", "crear-proyecto", str(tmp_path / "Proyecto Ñandú")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp_path, timeout=120,
    )

    assert resultado.returncode == 0, resultado.stderr
    # Encuentra su configuración (config/ del plugin) desde el venv.
    perfiles = subprocess.run(
        [str(python_del_venv(datos)), "-c", "from editorvideo.configuracion import cargar_perfiles; print(len(cargar_perfiles()))"],
        capture_output=True, text=True, cwd=tmp_path, timeout=120,
    )
    assert perfiles.stdout.strip() == "4", perfiles.stderr


@pytest.mark.red
def test_segunda_vez_no_reinstala(instalado):
    datos, _, _ = instalado
    fechas = {r: r.stat().st_mtime_ns for r in (datos / "instalacion.json", datos / "venv")}

    resultado = ejecutar("--datos", datos)

    assert resultado.returncode == 0, resultado.stderr
    assert "Ya estaba instalado; no hay cambios" in resultado.stdout
    for ruta, fecha in fechas.items():
        assert ruta.stat().st_mtime_ns == fecha


@pytest.mark.red
def test_no_escribe_en_la_cache_de_pip(instalado):
    _, cache, _ = instalado

    assert list(cache.iterdir()) == []


@pytest.mark.red
def test_sin_extras_no_hay_faster_whisper(instalado):
    datos, _, _ = instalado

    resultado = subprocess.run([str(python_del_venv(datos)), "-c", "import faster_whisper"], capture_output=True, timeout=120)

    assert resultado.returncode != 0


@pytest.mark.red
def test_no_quedan_temporales_en_datos(instalado):
    datos, _, _ = instalado

    assert sorted(p.name for p in datos.iterdir()) == ["instalacion.json", "venv"]


def test_sin_carpeta_de_datos():
    resultado = ejecutar()

    assert resultado.returncode == 1
    assert "Error: " in resultado.stderr
    assert "--datos" in resultado.stderr and "CLAUDE_PLUGIN_DATA" in resultado.stderr
    assert "Traceback" not in resultado.stderr


def test_usa_claude_plugin_data(tmp_path, monkeypatch):
    """Con la variable y sin red basta comprobar que la toma: un extra inexistente falla antes de pip."""
    resultado = ejecutar("--extras", "nube", env={"CLAUDE_PLUGIN_DATA": str(tmp_path / "datos")})

    assert resultado.returncode == 2
    assert "opción no válida" in resultado.stderr


def test_ayuda_en_espanol():
    resultado = ejecutar("--help")

    assert resultado.returncode == 0
    assert resultado.stdout.startswith("uso: ")
    assert "--datos" in resultado.stdout and "--extras" in resultado.stdout
    assert "usage:" not in resultado.stdout
