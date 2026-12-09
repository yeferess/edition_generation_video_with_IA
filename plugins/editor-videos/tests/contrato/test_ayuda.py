"""La ayuda de los siete subcomandos y de los dos scripts está en español (RNF-001)."""

import subprocess
import sys

import pytest

from conftest import RAIZ_PLUGIN

SUBCOMANDOS = ["crear-proyecto", "generar-prueba", "analizar", "validar", "seleccionar", "previsualizar", "renderizar"]
SCRIPTS = ["verificar_entorno.py", "instalar.py"]
EN_INGLES = ["usage:", "show this help message", "positional arguments", "optional arguments", "options:", "exit"]


def _sin_ingles(texto: str):
    for frase in EN_INGLES:
        assert frase not in texto, frase


def test_ayuda_general(ejecutar_cli):
    resultado = ejecutar_cli("--help")

    assert resultado.returncode == 0
    assert resultado.stdout.startswith("uso: editorvideo")
    for subcomando in SUBCOMANDOS:
        assert subcomando in resultado.stdout
    _sin_ingles(resultado.stdout)


@pytest.mark.parametrize("subcomando", SUBCOMANDOS)
def test_ayuda_de_cada_subcomando(ejecutar_cli, subcomando):
    resultado = ejecutar_cli(subcomando, "--help")

    assert resultado.returncode == 0
    assert resultado.stdout.startswith(f"uso: editorvideo {subcomando}")
    assert "muestra esta ayuda y termina" in resultado.stdout
    assert "opciones:" in resultado.stdout
    _sin_ingles(resultado.stdout)


@pytest.mark.parametrize("script", SCRIPTS)
def test_ayuda_de_los_scripts(script):
    resultado = subprocess.run(
        [sys.executable, "-I", "-S", str(RAIZ_PLUGIN / "scripts" / script), "--help"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )

    assert resultado.returncode == 0
    assert resultado.stdout.startswith(f"uso: {script}")
    assert "muestra esta ayuda y termina" in resultado.stdout
    _sin_ingles(resultado.stdout)


@pytest.mark.parametrize(
    "argumentos, esperado",
    [
        (["subcomando-que-no-existe"], "opción no válida"),
        (["validar"], "faltan los argumentos obligatorios"),
        (["analizar", "x", "--transcriptor", "otro"], "opción no válida"),
        (["seleccionar", "x", "plan.json", "--perfil"], "se esperaba un valor"),
    ],
)
def test_errores_de_uso_en_espanol(ejecutar_cli, argumentos, esperado):
    resultado = ejecutar_cli(*argumentos)

    assert resultado.returncode == 2
    assert esperado in resultado.stderr
    _sin_ingles(resultado.stderr)
