"""Contrato base de la CLI: ayuda en español y errores sin trazas (RNF-001, RNF-002, research R2)."""

import pytest

from editorvideo import __main__ as cli
from editorvideo.errores import ErrorEsperable


def test_ayuda_principal_en_espanol(ejecutar_cli):
    resultado = ejecutar_cli("--help")

    assert resultado.returncode == 0
    assert "uso:" in resultado.stdout
    assert "opciones" in resultado.stdout
    assert "muestra esta ayuda y termina" in resultado.stdout
    assert "usage:" not in resultado.stdout
    assert "show this help message" not in resultado.stdout


def test_sin_subcomando_es_error_de_uso_en_espanol(ejecutar_cli):
    resultado = ejecutar_cli()

    assert resultado.returncode == 2
    assert "uso:" in resultado.stderr
    assert "Traceback" not in resultado.stderr


def test_argumento_desconocido_es_error_de_uso_en_espanol(ejecutar_cli):
    resultado = ejecutar_cli("--no-existe")

    assert resultado.returncode == 2
    assert "argumentos no reconocidos" in resultado.stderr
    assert "unrecognized" not in resultado.stderr


def _parser_con(funcion):
    parser = cli.construir_parser()
    sub = parser.agregar_subcomando("probar", "Subcomando de prueba.")
    sub.add_argument("proyecto")
    sub.set_defaults(funcion=funcion)
    return parser


def test_error_esperable_sale_con_1_y_mensaje_en_espanol(tmp_path, capsys):
    def falla(args):
        raise ErrorEsperable("no existe el clip «x.mp4»")

    codigo = cli.main(["probar", str(tmp_path)], parser=_parser_con(falla))
    salida = capsys.readouterr()

    assert codigo == 1
    assert "Error: no existe el clip «x.mp4»" in salida.err
    assert "Traceback" not in salida.err + salida.out


def test_excepcion_inesperada_va_al_registro_sin_traza(tmp_path, capsys):
    def explota(args):
        raise RuntimeError("detalle interno")

    proyecto = tmp_path / "Proyecto Ñandú"
    proyecto.mkdir()
    codigo = cli.main(["probar", str(proyecto)], parser=_parser_con(explota))
    salida = capsys.readouterr()

    assert codigo == 1
    assert "Traceback" not in salida.err + salida.out
    assert "detalle interno" not in salida.err
    assert "Error inesperado" in salida.err
    registro = proyecto / "trabajo" / "registro.txt"
    assert registro.is_file()
    contenido = registro.read_text(encoding="utf-8")
    assert "Traceback" in contenido
    assert "detalle interno" in contenido


def test_subcomando_correcto_sale_con_0(tmp_path):
    codigo = cli.main(["probar", str(tmp_path)], parser=_parser_con(lambda args: None))
    assert codigo == 0


@pytest.mark.parametrize("argv", [["--help"], ["probar", "--help"]])
def test_ayuda_de_subcomandos_en_espanol(argv, capsys):
    parser = _parser_con(lambda args: None)
    with pytest.raises(SystemExit) as salida:
        parser.parse_args(argv)
    texto = capsys.readouterr().out

    assert salida.value.code == 0
    assert "uso:" in texto
    assert "usage:" not in texto


def test_salida_en_utf8_sin_variables_de_entorno(tmp_path):
    """Claude lee la salida por una tubería y no fija PYTHONIOENCODING ni PYTHONUTF8."""
    import os
    import subprocess
    import sys

    from conftest import MOTOR

    entorno = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    entorno["PYTHONPATH"] = str(MOTOR)
    resultado = subprocess.run(
        [sys.executable, "-m", "editorvideo", "crear-proyecto", str(tmp_path / "Proyecto Ñandú")],
        capture_output=True, env=entorno, timeout=60,
    )

    assert resultado.returncode == 0
    assert "Proyecto Ñandú".encode("utf-8") in resultado.stdout
