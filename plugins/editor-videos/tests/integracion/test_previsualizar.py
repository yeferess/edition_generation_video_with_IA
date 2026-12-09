"""Previsualización (contracts/previsualizar.md; HU7; FR-020)."""

import json
import re
import subprocess

import pytest

pytestmark = pytest.mark.requiere_ffmpeg


@pytest.fixture
def analizado(proyecto_copia, ejecutar_cli):
    assert ejecutar_cli("analizar", proyecto_copia, "--transcriptor", "simulado").returncode == 0
    return proyecto_copia


def _propuesta(proyecto, plan="a"):
    return proyecto / "salida" / "propuestas" / f"plan-{plan}.mp4"


def _dimensiones(datos):
    video = [f for f in datos["streams"] if f["codec_type"] == "video"][0]
    return video["width"], video["height"]


def _gris(ruta, instante, recorte):
    return subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-ss", str(instante), "-i", str(ruta), "-frames:v", "1",
         "-vf", f"{recorte},format=gray", "-f", "rawvideo", "-"],
        capture_output=True, check=True,
    ).stdout


def test_baja_resolucion_y_duracion(analizado, ejecutar_cli, sondear):
    resultado = ejecutar_cli("previsualizar", analizado, "plan-a.v1.json")

    assert resultado.returncode == 0, resultado.stderr
    assert "Previsualización: salida/propuestas/plan-a.mp4 (10,0 s, 304x540)" in resultado.stdout
    assert "Aviso: el clip «escena.mp4» es horizontal y el perfil vertical" in resultado.stdout
    datos = sondear(_propuesta(analizado))
    ancho, alto = _dimensiones(datos)
    assert (ancho, alto) == (304, 540)
    assert min(ancho, alto) <= 540 and ancho % 2 == 0 and alto % 2 == 0
    assert float(datos["format"]["duration"]) == pytest.approx(10.0, abs=0.1)
    assert not any((analizado / "trabajo" / "temporal").iterdir())


@pytest.mark.parametrize(
    "extra, esperado",
    [(["--perfil", "instagram_carrusel"], (432, 540)), (["--perfil", "personalizado", "--ancho", "1280", "--alto", "720"], (540, 304))],
)
def test_otros_perfiles(analizado, ejecutar_cli, sondear, extra, esperado):
    resultado = ejecutar_cli("previsualizar", analizado, "plan-a.v1.json", *extra)

    assert resultado.returncode == 0, resultado.stderr
    assert _dimensiones(sondear(_propuesta(analizado))) == esperado


def test_lleva_subtitulos(analizado, ejecutar_cli):
    planes = analizado / "trabajo" / "planes"
    datos = json.loads((planes / "plan-a.v1.json").read_text(encoding="utf-8"))
    datos["id"] = "n"
    datos["subtitulos"]["activado"] = False
    (planes / "plan-n.v1.json").write_text(json.dumps(datos), encoding="utf-8")

    assert ejecutar_cli("previsualizar", analizado, "plan-a.v1.json").returncode == 0
    assert ejecutar_cli("previsualizar", analizado, "plan-n.v1.json").returncode == 0

    # Primera frase simulada de escena.mp4: 0,5–2,5 s del clip → 0–1,5 s del video (el tramo empieza en 1 s).
    franja = "crop=304:40:0:372"  # ~70 % de 540
    con = _gris(_propuesta(analizado, "a"), 1.0, franja)
    sin = _gris(_propuesta(analizado, "n"), 1.0, franja)
    assert sum(abs(a - b) for a, b in zip(con, sin)) / len(con) > 5


def test_sin_transcripcion_avisa(proyecto_copia, ejecutar_cli, sondear):
    """Sin análisis vigente no hay transcripción: sale igual, sin subtítulos."""
    resultado = ejecutar_cli("previsualizar", proyecto_copia, "plan-a.v1.json")

    assert resultado.returncode == 0, resultado.stderr
    assert "Aviso: no hay transcripción; la previsualización va sin subtítulos" in resultado.stdout
    assert _propuesta(proyecto_copia).is_file()


def test_plan_invalido_no_crea_video(analizado, ejecutar_cli):
    planes = analizado / "trabajo" / "planes"
    datos = json.loads((planes / "plan-a.v1.json").read_text(encoding="utf-8"))
    datos["id"] = "b"
    datos["clips"][0]["hasta"] = 9.0
    (planes / "plan-b.v1.json").write_text(json.dumps(datos), encoding="utf-8")

    resultado = ejecutar_cli("previsualizar", analizado, "plan-b.v1.json")

    assert resultado.returncode == 1
    assert "supera la duración del clip" in resultado.stderr
    assert not _propuesta(analizado, "b").exists()


def test_usa_el_perfil_de_la_seleccion(analizado, ejecutar_cli, sondear):
    seleccion = ejecutar_cli("seleccionar", analizado, "plan-a.v1.json", "--perfil", "instagram_carrusel")
    assert seleccion.returncode == 0, seleccion.stderr

    resultado = ejecutar_cli("previsualizar", analizado, "plan-a.v1.json")

    assert resultado.returncode == 0, resultado.stderr
    assert _dimensiones(sondear(_propuesta(analizado))) == (432, 540)


def test_se_sobrescribe_sin_preguntar(analizado, ejecutar_cli):
    _propuesta(analizado).write_bytes(b"version vieja")

    resultado = ejecutar_cli("previsualizar", analizado, "plan-a.v1.json")

    assert resultado.returncode == 0, resultado.stderr
    assert _propuesta(analizado).read_bytes() != b"version vieja"


def test_ayuda(ejecutar_cli):
    resultado = ejecutar_cli("previsualizar", "--help")

    assert resultado.stdout.startswith("uso: editorvideo previsualizar")
    assert re.search(r"--perfil", resultado.stdout)
    assert "usage:" not in resultado.stdout
