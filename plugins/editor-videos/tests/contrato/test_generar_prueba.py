"""Contrato de `editorvideo generar-prueba` (contracts/generar-prueba.md, HU4; research R10)."""

import hashlib
import json

import pytest

from editorvideo.esquemas.plan import PlanEdicion

pytestmark = pytest.mark.requiere_ffmpeg

ARCHIVOS = [
    "entrada/originales/escena.mp4",
    "entrada/originales/vertical.mp4",
    "entrada/originales/mudo.mp4",
    "entrada/solicitud.txt",
    "trabajo/planes/plan-a.v1.json",
]


def _hash(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _flujos(datos, tipo):
    return [flujo for flujo in datos["streams"] if flujo["codec_type"] == tipo]


@pytest.fixture
def generado(proyecto_prueba):
    """Proyecto generado una vez por sesión (conftest.py); aquí solo se lee."""
    return proyecto_prueba


def test_mensaje_de_exito(tmp_path, ejecutar_cli):
    resultado = ejecutar_cli("generar-prueba", str(tmp_path / "Proyecto Ñandú"))

    assert resultado.returncode == 0, resultado.stderr
    assert "Material de prueba generado en" in resultado.stdout
    assert "Proyecto Ñandú" in resultado.stdout


@pytest.mark.parametrize(
    "nombre, ancho, alto, duracion, con_audio",
    [
        ("escena.mp4", 1280, 720, 7.0, True),
        ("vertical.mp4", 720, 1280, 5.0, True),
        ("mudo.mp4", 1280, 720, 3.0, False),
    ],
)
def test_clips_generados(generado, sondear, nombre, ancho, alto, duracion, con_audio):
    datos = sondear(generado / "entrada" / "originales" / nombre)

    video = _flujos(datos, "video")
    assert len(video) == 1
    assert (video[0]["width"], video[0]["height"]) == (ancho, alto)
    assert float(datos["format"]["duration"]) == pytest.approx(duracion, abs=0.05)
    assert bool(_flujos(datos, "audio")) is con_audio


def test_estructura_solicitud_y_plan(generado):
    for carpeta in ("entrada/referencias", "entrada/ejemplos/buenos", "salida/propuestas", "salida/final"):
        assert (generado / carpeta).is_dir()
    assert (generado / "entrada" / "solicitud.txt").read_text(encoding="utf-8").strip()

    ruta = generado / "trabajo" / "planes" / "plan-a.v1.json"
    plan = PlanEdicion.model_validate(json.loads(ruta.read_text(encoding="utf-8")))
    assert [(c.archivo, c.desde, c.hasta) for c in plan.clips] == [
        ("escena.mp4", 1.0, 6.0),
        ("vertical.mp4", 0.0, 3.0),
        ("mudo.mp4", 0.0, 2.0),
    ]
    assert plan.subtitulos.activado is True


def test_es_determinista(generado, tmp_path, ejecutar_cli):
    otro = tmp_path / "otra carpeta ñ"
    assert ejecutar_cli("generar-prueba", str(otro)).returncode == 0

    for archivo in ARCHIVOS:
        assert _hash(generado / archivo) == _hash(otro / archivo), archivo


def test_no_sobrescribe_sin_permiso(tmp_path, ejecutar_cli):
    proyecto = tmp_path / "Proyecto Ñandú"
    ajeno = proyecto / "entrada" / "originales" / "escena.mp4"
    ajeno.parent.mkdir(parents=True)
    ajeno.write_bytes(b"video del cliente")
    antes = _hash(ajeno)

    resultado = ejecutar_cli("generar-prueba", str(proyecto))

    assert resultado.returncode == 1
    assert "ya existe «escena.mp4» en entrada/originales/" in resultado.stderr
    assert "--sobrescribir" in resultado.stderr
    assert "Traceback" not in resultado.stderr
    assert _hash(ajeno) == antes
    assert not (proyecto / "entrada" / "originales" / "vertical.mp4").exists()
    assert not (proyecto / "trabajo" / "planes" / "plan-a.v1.json").exists()


def test_proyecto_recien_creado_admite_el_material(tmp_path, ejecutar_cli):
    """El `solicitud.txt` vacío que deja crear-proyecto no cuenta como archivo existente."""
    proyecto = tmp_path / "Proyecto Ñandú"
    assert ejecutar_cli("crear-proyecto", str(proyecto)).returncode == 0

    resultado = ejecutar_cli("generar-prueba", str(proyecto))

    assert resultado.returncode == 0, resultado.stderr


def test_sobrescribir_solo_toca_el_material(generado, tmp_path, ejecutar_cli):
    proyecto = tmp_path / "Proyecto Ñandú"
    ajeno = proyecto / "entrada" / "originales" / "escena.mp4"
    ajeno.parent.mkdir(parents=True)
    ajeno.write_bytes(b"video del cliente")
    mio = proyecto / "entrada" / "originales" / "mio.mp4"
    mio.write_bytes(b"otro video del cliente")
    antes = _hash(mio)

    resultado = ejecutar_cli("generar-prueba", str(proyecto), "--sobrescribir")

    assert resultado.returncode == 0, resultado.stderr
    assert _hash(mio) == antes
    for archivo in ARCHIVOS:
        assert _hash(proyecto / archivo) == _hash(generado / archivo), archivo


def test_sin_ffmpeg_da_error_en_espanol(tmp_path, ejecutar_cli):
    vacio = tmp_path / "sin programas"
    vacio.mkdir()
    proyecto = tmp_path / "Proyecto Ñandú"

    resultado = ejecutar_cli("generar-prueba", str(proyecto), env={"PATH": str(vacio)})

    assert resultado.returncode == 1
    assert "Error: no se encontró ffmpeg; ejecuta la verificación del entorno" in resultado.stderr
    assert not proyecto.exists()


@pytest.mark.parametrize("args", [["generar-prueba", "--help"]])
def test_ayuda_en_espanol(ejecutar_cli, args):
    resultado = ejecutar_cli(*args)

    assert resultado.returncode == 0
    assert resultado.stdout.startswith("uso: editorvideo generar-prueba")
    assert "--sobrescribir" in resultado.stdout
    assert "usage:" not in resultado.stdout
