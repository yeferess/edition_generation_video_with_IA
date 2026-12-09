"""Instala el entorno de Python del plugin en su carpeta de datos (HU2; research R12).

Solo usa la biblioteca estándar. No escribe nada fuera de la carpeta de datos (RNF-003) y no
reinstala si nada cambió (FR-005).

    python instalar.py [--datos DIR] [--extras local]
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

RAIZ_PLUGIN = Path(__file__).resolve().parents[1]
MOTOR = RAIZ_PLUGIN / "motor"
EXTRAS_DISPONIBLES = ("local",)


# --- argparse en español (los scripts no pueden importar el motor) -------------------------

_TRADUCCIONES = [
    (r"^unrecognized arguments: (.*)$", r"argumentos no reconocidos: \1"),
    (r"^argument (.*?): expected one argument$", r"argumento \1: se esperaba un valor"),
    (r"^argument (.*?): invalid choice: (.*?) \(choose from (.*)\)$", r"argumento \1: opción no válida: \2 (elige entre \3)"),
]


class _Formato(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        return super().add_usage(usage, actions, groups, "uso: " if prefix is None else prefix)


class ParserEs(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, formatter_class=_Formato, add_help=False, **kwargs)
        self._positionals.title = "argumentos posicionales"
        self._optionals.title = "opciones"
        self.add_argument("-h", "--help", action="help", help="muestra esta ayuda y termina")

    def error(self, message):
        for patron, reemplazo in _TRADUCCIONES:
            if re.match(patron, message):
                message = re.sub(patron, reemplazo, message)
                break
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {message}\n")


class ErrorInstalacion(Exception):
    pass


# --- instalación ---------------------------------------------------------------------------


def python_del_venv(carpeta_venv: Path) -> Path:
    if os.name == "nt":
        return carpeta_venv / "Scripts" / "python.exe"
    return carpeta_venv / "bin" / "python"


def huella_motor() -> str:
    return hashlib.sha256((MOTOR / "pyproject.toml").read_bytes()).hexdigest()


def leer_registro(datos: Path) -> dict:
    try:
        return json.loads((datos / "instalacion.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ya_instalado(datos: Path, extras: list[str]) -> bool:
    """Mismo pyproject, mismo motor y los extras pedidos ya instalados: no hay nada que hacer."""
    registro = leer_registro(datos)
    return (
        python_del_venv(datos / "venv").is_file()
        and registro.get("hash_pyproject") == huella_motor()
        and registro.get("motor") == str(MOTOR)
        and set(extras) <= set(registro.get("extras", []))
    )


def motivo(salida: str) -> str:
    lineas = [l.strip() for l in salida.splitlines() if l.strip()]
    errores = [l for l in lineas if l.lower().startswith("error")]
    return (errores or lineas or ["pip terminó con error"])[-1]


def _pip(python: str, argumentos: list[str], entorno: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [python, "-m", "pip", "install", "--no-cache-dir", "--quiet", *argumentos],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno,
    )


def _guardar_raiz(python: str, entorno: dict) -> subprocess.CompletedProcess:
    """Guarda la ruta del plugin dentro del paquete instalado, para que encuentre `config/`."""
    codigo = (
        "import sys, pathlib, editorvideo; "
        "pathlib.Path(editorvideo.__file__).with_name('_raiz_plugin.txt')"
        ".write_text(sys.argv[1] + '\\n', encoding='utf-8')"
    )
    return subprocess.run(
        [python, "-c", codigo, str(RAIZ_PLUGIN)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno,
    )


def instalar(datos: Path, extras: list[str]) -> str:
    if ya_instalado(datos, extras):
        return "Ya estaba instalado; no hay cambios"

    carpeta_venv = datos / "venv"
    nuevo = not python_del_venv(carpeta_venv).is_file()
    datos.mkdir(parents=True, exist_ok=True)
    if nuevo:
        venv.EnvBuilder(with_pip=True, clear=carpeta_venv.exists()).create(carpeta_venv)

    # Los temporales de pip van dentro de la carpeta de datos y se borran al terminar (RNF-003).
    temporal = datos / "tmp-instalacion"
    temporal.mkdir(exist_ok=True)
    entorno = dict(os.environ)
    entorno.update(
        {
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PIP_NO_CACHE_DIR": "1",
            "PYTHONNOUSERSITE": "1",
            "TMP": str(temporal),
            "TEMP": str(temporal),
            "TMPDIR": str(temporal),
        }
    )
    entorno.pop("PIP_CACHE_DIR", None)
    instalados = sorted(set(extras) | (set(leer_registro(datos).get("extras", [])) if not nuevo else set()))
    python = str(python_del_venv(carpeta_venv))
    try:
        # Se construye desde una copia: setuptools escribe `*.egg-info` y `build/` junto al
        # código, y la carpeta del plugin no se toca (puede ser de solo lectura en Cowork).
        copia = temporal / "motor"
        shutil.copytree(MOTOR, copia, ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "build", "dist"))
        especificacion = f"{copia}[{','.join(instalados)}]" if instalados else str(copia)
        pasos = [[especificacion]]
        if not nuevo:
            # Con la misma versión pip no reemplaza el código: se fuerza solo el motor.
            pasos.append(["--force-reinstall", "--no-deps", str(copia)])
        for argumentos in pasos:
            resultado = _pip(python, argumentos, entorno)
            if resultado.returncode != 0:
                break
        else:
            resultado = _guardar_raiz(python, entorno)
    finally:
        shutil.rmtree(temporal, ignore_errors=True)
    if resultado.returncode != 0:
        if nuevo:
            shutil.rmtree(carpeta_venv, ignore_errors=True)  # el venv queda como estaba: sin crear
        raise ErrorInstalacion(
            f"no se pudieron instalar las dependencias: {motivo(resultado.stderr or resultado.stdout)}"
        )

    registro = {"hash_pyproject": huella_motor(), "motor": str(MOTOR), "extras": instalados}
    (datos / "instalacion.json").write_text(json.dumps(registro, indent=2) + "\n", encoding="utf-8")
    mensajes = [f"Entorno instalado en {datos}"]
    mensajes += [f"Extra «{extra}» instalado" for extra in extras]
    return "\n".join(mensajes)


def main(argv=None) -> int:
    # UTF-8 siempre: en Windows la salida a una tubería (como la lee Claude) sería cp1252.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    parser = ParserEs(
        prog="instalar.py",
        description="Crea el entorno de Python del plugin en su carpeta de datos e instala el motor. "
        "Si nada cambió, no reinstala.",
    )
    parser.add_argument(
        "--datos", metavar="DIR", type=Path,
        help="carpeta de datos del plugin; por defecto, la variable CLAUDE_PLUGIN_DATA",
    )
    parser.add_argument(
        "--extras", choices=EXTRAS_DISPONIBLES, action="append", default=[],
        help="instala además el extra indicado (local: transcripción con faster-whisper)",
    )
    args = parser.parse_args(argv)

    datos = args.datos or (Path(os.environ["CLAUDE_PLUGIN_DATA"]) if os.environ.get("CLAUDE_PLUGIN_DATA") else None)
    if datos is None:
        print("Error: falta la carpeta de datos; usa --datos DIR o define CLAUDE_PLUGIN_DATA", file=sys.stderr)
        return 1
    try:
        print(instalar(datos.expanduser().resolve(), sorted(set(args.extras))))
    except ErrorInstalacion as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Error: no se pudo escribir en la carpeta de datos: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as error:  # nunca una traza en pantalla (RNF-002)
        print(f"Error inesperado al instalar: {error}", file=sys.stderr)
        sys.exit(1)
