"""Contrato de `editorvideo crear-proyecto` (contracts/crear-proyecto.md, HU3)."""

import hashlib

CARPETAS = [
    "entrada/originales",
    "entrada/referencias",
    "entrada/ejemplos/buenos",
    "entrada/ejemplos/malos",
    "trabajo",
    "salida/propuestas",
    "salida/final",
]


def _hash(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def test_crea_la_estructura_completa_con_espacios_y_acentos(tmp_path, ejecutar_cli):
    proyecto = tmp_path / "Mis Videos" / "Proyecto Ñandú"

    resultado = ejecutar_cli("crear-proyecto", str(proyecto))

    assert resultado.returncode == 0, resultado.stderr
    assert "Proyecto creado en" in resultado.stdout
    assert "Proyecto Ñandú" in resultado.stdout
    for carpeta in CARPETAS:
        assert (proyecto / carpeta).is_dir(), carpeta
    solicitud = proyecto / "entrada" / "solicitud.txt"
    assert solicitud.is_file()
    assert solicitud.read_bytes() == b""


def test_repetir_no_borra_ni_sobrescribe(tmp_path, ejecutar_cli):
    proyecto = tmp_path / "Mis Videos" / "Proyecto Ñandú"
    assert ejecutar_cli("crear-proyecto", str(proyecto)).returncode == 0

    clip = proyecto / "entrada" / "originales" / "escena ñ.mp4"
    clip.write_bytes(b"\x00\x01contenido del clip")
    solicitud = proyecto / "entrada" / "solicitud.txt"
    solicitud.write_text("Quiero un reel de 30 segundos, ¡con subtítulos!", encoding="utf-8")
    (proyecto / "salida" / "final").rmdir()
    hashes = {clip: _hash(clip), solicitud: _hash(solicitud)}

    resultado = ejecutar_cli("crear-proyecto", str(proyecto))

    assert resultado.returncode == 0, resultado.stderr
    assert "El proyecto ya existía; se completaron las carpetas que faltaban" in resultado.stdout
    assert (proyecto / "salida" / "final").is_dir()
    for ruta, valor in hashes.items():
        assert _hash(ruta) == valor, ruta


def test_ruta_que_es_un_archivo_da_error(tmp_path, ejecutar_cli):
    archivo = tmp_path / "no soy carpeta ñ.txt"
    archivo.write_text("hola", encoding="utf-8")

    resultado = ejecutar_cli("crear-proyecto", str(archivo))

    assert resultado.returncode == 1
    assert "Error: " in resultado.stderr
    assert "es un archivo, no una carpeta" in resultado.stderr
    assert "Traceback" not in resultado.stderr
    assert archivo.read_text(encoding="utf-8") == "hola"


def test_ayuda_en_espanol(ejecutar_cli):
    resultado = ejecutar_cli("crear-proyecto", "--help")

    assert resultado.returncode == 0
    assert resultado.stdout.startswith("uso: editorvideo crear-proyecto")
    assert "PROYECTO" in resultado.stdout
    assert "usage:" not in resultado.stdout
    assert "show this help" not in resultado.stdout


def test_ayuda_general_lista_el_subcomando(ejecutar_cli):
    assert "crear-proyecto" in ejecutar_cli("--help").stdout


def test_falta_la_ruta(ejecutar_cli):
    resultado = ejecutar_cli("crear-proyecto")

    assert resultado.returncode == 2
    assert "faltan los argumentos obligatorios" in resultado.stderr
