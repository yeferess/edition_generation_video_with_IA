"""Esqueleto del plugin (contracts/plugin.md; HU9; FR-032 a FR-035; principio V)."""

import json
import os
import shutil
import subprocess

import pytest

from conftest import RAIZ_PLUGIN

LIMITE_BYTES = 200 * 1024 * 1024
LIMITE_ARCHIVOS = 5000
# Lo que genera el trabajo local y no se distribuye con el plugin.
IGNORADOS = {"__pycache__", ".pytest_cache", "build", "dist"}


def _archivos_distribuidos():
    for ruta in RAIZ_PLUGIN.rglob("*"):
        partes = set(ruta.relative_to(RAIZ_PLUGIN).parts)
        if partes & IGNORADOS or any(p.endswith(".egg-info") for p in partes):
            continue
        if ruta.is_file():
            yield ruta


def test_claude_plugin_validate():
    claude = shutil.which("claude")
    if claude is None:
        if os.environ.get("EDITORVIDEO_ENTREGA") == "1":
            pytest.fail("antes de publicar, `claude plugin validate` es obligatorio y `claude` no está en el PATH")
        pytest.skip("`claude` no está en el PATH (solo es obligatorio con EDITORVIDEO_ENTREGA=1)")

    resultado = subprocess.run(
        [claude, "plugin", "validate", str(RAIZ_PLUGIN)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )

    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


def test_manifiesto():
    datos = json.loads((RAIZ_PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))

    assert datos["name"] == "editor-videos"
    assert datos["version"] == "0.1.0"
    assert datos["description"].strip()
    for clave in ("skills", "commands", "agents", "hooks"):
        assert clave not in datos  # llegan en la feature 2


def test_sin_bin_ni_claude_md():
    assert not [r for r in RAIZ_PLUGIN.rglob("bin") if r.is_dir()]
    assert not list(RAIZ_PLUGIN.rglob("CLAUDE.md"))


def test_tamano_y_cantidad_de_archivos():
    archivos = list(_archivos_distribuidos())

    assert len(archivos) < LIMITE_ARCHIVOS
    assert sum(r.stat().st_size for r in archivos) < LIMITE_BYTES


def test_sin_binarios_ni_modelos():
    """La única excepción es la fuente libre de config/fuentes/ (research R6)."""
    prohibidas = {".exe", ".dll", ".so", ".dylib", ".bin", ".pt", ".onnx", ".gguf", ".safetensors"}
    sospechosos = [
        r for r in _archivos_distribuidos()
        if r.suffix.lower() in prohibidas or (r.suffix.lower() == ".ttf" and r.parent.name != "fuentes")
    ]
    assert sospechosos == []


def test_readme_en_espanol_con_el_ejemplo_completo():
    texto = (RAIZ_PLUGIN / "README.md").read_text(encoding="utf-8")

    for seccion in ("Requisitos", "Verificar el entorno", "Instalar", "Ejemplo"):
        assert seccion in texto
    posiciones = [
        texto.index(f"editorvideo {paso}")
        for paso in ("generar-prueba", "analizar", "validar", "seleccionar", "previsualizar", "renderizar")
    ]
    assert posiciones == sorted(posiciones)
    assert "--transcriptor simulado" in texto
    assert "verificar_entorno.py" in texto and "instalar.py" in texto
