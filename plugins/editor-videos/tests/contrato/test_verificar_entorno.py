"""Contrato de `scripts/verificar_entorno.py` (contracts/verificar_entorno.md; HU1; research R13)."""

import importlib.util
import json
import platform
import subprocess
import sys

import pytest

from conftest import RAIZ_PLUGIN

SCRIPT = RAIZ_PLUGIN / "scripts" / "verificar_entorno.py"
# En macOS, el `ffmpeg` básico de Homebrew no trae libass (no incrusta subtítulos).
COMANDO_MAC = "brew install ffmpeg-full && brew link --force --overwrite ffmpeg-full"
COMANDOS = {"Windows": "winget install Gyan.FFmpeg", "Darwin": COMANDO_MAC}
COMANDO_SISTEMA = COMANDOS.get(platform.system(), "sudo apt install ffmpeg")


def ejecutar(*args, env=None, aislado=True):
    """Lo ejecuta como lo haría Claude: un Python sin el venv ni paquetes de terceros (-I -S)."""
    opciones = ["-I", "-S"] if aislado else []
    import os

    entorno = dict(os.environ)
    entorno.update(env or {})
    return subprocess.run(
        [sys.executable, *opciones, str(SCRIPT), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno, timeout=120,
    )


def _modulo():
    especificacion = importlib.util.spec_from_file_location("verificar_entorno", SCRIPT)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


@pytest.mark.requiere_ffmpeg
def test_entorno_completo_esta_listo():
    resultado = ejecutar()

    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert f"Python {sys.version_info.major}.{sys.version_info.minor}: correcto" in resultado.stdout
    assert "ffmpeg: correcto" in resultado.stdout
    assert "ffprobe: correcto" in resultado.stdout
    assert "ffmpeg con subtítulos: correcto" in resultado.stdout
    assert "Resultado: listo" in resultado.stdout


def test_sin_ffmpeg_indica_como_instalarlo(tmp_path):
    vacio = tmp_path / "sin programas"
    vacio.mkdir()

    resultado = ejecutar(env={"PATH": str(vacio)})

    assert resultado.returncode != 0
    salida = resultado.stdout + resultado.stderr
    assert f"Falta ffmpeg. Para instalarlo ejecuta: {COMANDO_SISTEMA}" in salida
    assert "Falta ffprobe." in salida
    assert "Resultado: faltan componentes" in salida
    assert "Traceback" not in salida


@pytest.mark.parametrize(
    "sistema, esperado",
    [("Windows", "winget install Gyan.FFmpeg"), ("Darwin", COMANDO_MAC), ("Linux", "sudo apt install ffmpeg")],
)
def test_comando_de_instalacion_por_sistema(sistema, esperado):
    assert _modulo().comando_ffmpeg(sistema) == esperado


def test_python_antiguo():
    modulo = _modulo()

    ok, mensaje = modulo.comprobar_python((3, 9, 7), "Windows")

    assert ok is False
    assert "Se necesita Python 3.10 o superior; tienes 3.9." in mensaje
    assert "winget" in mensaje


def test_datos_informa_sin_cambiar_el_resultado(tmp_path):
    datos = tmp_path / "datos plugin ñ"
    vacio = tmp_path / "sin programas"
    vacio.mkdir()

    sin_venv = ejecutar("--datos", datos, env={"PATH": str(vacio)})
    assert "Entorno del plugin: no instalado" in sin_venv.stdout

    (datos / "venv").mkdir(parents=True)
    (datos / "instalacion.json").write_text(json.dumps({"hash_pyproject": "x", "extras": ["local"]}), encoding="utf-8")
    con_venv = ejecutar("--datos", datos, env={"PATH": str(vacio)})

    assert "Entorno del plugin: instalado" in con_venv.stdout
    assert "Extra «local» (transcripción): instalado" in con_venv.stdout
    assert con_venv.returncode == sin_venv.returncode
    assert not (datos / "algo").exists()


def test_nunca_instala_nada(tmp_path):
    datos = tmp_path / "datos"

    ejecutar("--datos", datos)

    assert not datos.exists()


def test_ayuda_en_espanol():
    resultado = ejecutar("--help")

    assert resultado.returncode == 0
    assert resultado.stdout.startswith("uso: ")
    assert "--datos" in resultado.stdout
    assert "muestra esta ayuda y termina" in resultado.stdout
    assert "usage:" not in resultado.stdout
    assert "options:" not in resultado.stdout


def test_argumento_desconocido_en_espanol():
    resultado = ejecutar("--otro")

    assert resultado.returncode == 2
    assert "argumentos no reconocidos" in resultado.stderr


LISTA_CON_SUBTITLES = " ... scdet  V->V  Detect scene change\n ... subtitles  V->V  Render text subtitles\n"
LISTA_SIN_SUBTITLES = " ... scdet  V->V  Detect scene change\n"


def test_ffmpeg_con_subtitulos_esta_correcto():
    ok, mensaje = _modulo().comprobar_subtitulos(LISTA_CON_SUBTITLES, "Darwin")

    assert ok
    assert mensaje == "ffmpeg con subtítulos: correcto"


@pytest.mark.parametrize("sistema", ["Darwin", "Windows", "Linux"])
def test_ffmpeg_sin_subtitulos_indica_la_version_completa(sistema):
    ok, mensaje = _modulo().comprobar_subtitulos(LISTA_SIN_SUBTITLES, sistema)

    assert not ok
    assert "no puede incrustar subtítulos" in mensaje
    assert "libass" in mensaje
    assert _modulo().comando_ffmpeg(sistema) in mensaje
