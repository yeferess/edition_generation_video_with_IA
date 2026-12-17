"""Verifica que el equipo tenga lo necesario para editar videos (HU1; research R13).

Solo usa la biblioteca estándar, así que funciona antes de instalar nada (FR-003).
Nunca instala nada.

    python verificar_entorno.py [--datos DIR]
"""

import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

VERSION_MINIMA = (3, 10)

COMANDOS_FFMPEG = {
    "Windows": "winget install Gyan.FFmpeg",
    # El `ffmpeg` básico de Homebrew no trae libass y no puede incrustar subtítulos.
    # `ffmpeg-full` sí; es «keg-only», por eso hay que enlazarlo para que quede en el PATH.
    "Darwin": "brew install ffmpeg-full && brew link --force --overwrite ffmpeg-full",
}
COMANDO_FFMPEG_LINUX = "sudo apt install ffmpeg"

COMANDOS_PYTHON = {
    "Windows": "winget install Python.Python.3.12",
    "Darwin": "brew install python@3.12",
}
COMANDO_PYTHON_LINUX = "sudo apt install python3"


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


# --- comprobaciones ------------------------------------------------------------------------


def comando_ffmpeg(sistema: str) -> str:
    return COMANDOS_FFMPEG.get(sistema, COMANDO_FFMPEG_LINUX)


def comprobar_python(version: tuple, sistema: str) -> tuple[bool, str]:
    mayor, menor = version[0], version[1]
    if (mayor, menor) >= VERSION_MINIMA:
        return True, f"Python {mayor}.{menor}: correcto"
    comando = COMANDOS_PYTHON.get(sistema, COMANDO_PYTHON_LINUX)
    return False, (
        f"Se necesita Python {VERSION_MINIMA[0]}.{VERSION_MINIMA[1]} o superior; tienes {mayor}.{menor}. "
        f"Para instalarlo ejecuta: {comando}"
    )


def comprobar_programa(nombre: str, sistema: str) -> tuple[bool, str]:
    ruta = shutil.which(nombre)
    if ruta is not None:
        try:
            resultado = subprocess.run(
                [ruta, "-version"], capture_output=True, text=True, errors="replace", timeout=30
            )
            if resultado.returncode == 0:
                return True, f"{nombre}: correcto"
        except (OSError, subprocess.SubprocessError):
            pass
    return False, f"Falta {nombre}. Para instalarlo ejecuta: {comando_ffmpeg(sistema)}"


def comprobar_subtitulos(lista_filtros: str, sistema: str) -> tuple[bool, str]:
    """`lista_filtros` es la salida de `ffmpeg -filters`; hace falta el filtro «subtitles»."""
    for linea in lista_filtros.splitlines():
        partes = linea.split()
        if len(partes) >= 3 and partes[1] == "subtitles" and "->" in partes[2]:
            return True, "ffmpeg con subtítulos: correcto"
    return False, (
        "Tu ffmpeg no puede incrustar subtítulos (le falta el filtro «subtitles», que viene con libass). "
        f"Para instalar la versión completa ejecuta: {comando_ffmpeg(sistema)}"
    )


def lista_filtros() -> str:
    try:
        resultado = subprocess.run(
            [shutil.which("ffmpeg") or "ffmpeg", "-hide_banner", "-filters"],
            capture_output=True, text=True, errors="replace", timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return resultado.stdout


def estado_datos(datos: Path) -> list[str]:
    """Solo informativo: no cambia el resultado."""
    instalado = (datos / "venv").is_dir()
    lineas = [
        f"Entorno del plugin: instalado en {datos}"
        if instalado
        else "Entorno del plugin: no instalado (ejecuta instalar.py)"
    ]
    extras = []
    try:
        extras = json.loads((datos / "instalacion.json").read_text(encoding="utf-8")).get("extras", [])
    except (OSError, ValueError, AttributeError):
        pass
    estado = "instalado" if instalado and "local" in extras else "no instalado (opcional)"
    lineas.append(f"Extra «local» (transcripción): {estado}")
    return lineas


def main(argv=None) -> int:
    # UTF-8 siempre: en Windows, la salida a una tubería (como la lee Claude) sería cp1252
    # y las tildes llegarían rotas; con -I tampoco se respeta PYTHONIOENCODING.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    parser = ParserEs(
        prog="verificar_entorno.py",
        description="Comprueba que estén instalados Python 3.10 o superior, ffmpeg (con subtítulos) y ffprobe. "
        "No instala nada: si falta algo, dice cómo instalarlo.",
    )
    parser.add_argument(
        "--datos", metavar="DIR", type=Path,
        help="carpeta de datos del plugin; informa además si el entorno y sus extras están instalados",
    )
    args = parser.parse_args(argv)

    sistema = platform.system()
    resultados = [
        comprobar_python(sys.version_info, sistema),
        comprobar_programa("ffmpeg", sistema),
        comprobar_programa("ffprobe", sistema),
    ]
    if resultados[1][0]:  # solo si ffmpeg está: si falta, ya se dijo cómo instalarlo
        resultados.append(comprobar_subtitulos(lista_filtros(), sistema))
    for _, mensaje in resultados:
        print(mensaje)
    if args.datos is not None:
        for linea in estado_datos(args.datos):
            print(linea)

    listo = all(ok for ok, _ in resultados)
    print("Resultado: listo" if listo else "Resultado: faltan componentes")
    return 0 if listo else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as error:  # nunca una traza en pantalla (RNF-002)
        print(f"Error inesperado al verificar el entorno: {error}", file=sys.stderr)
        sys.exit(1)
