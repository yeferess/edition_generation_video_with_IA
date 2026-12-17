"""FFmpeg sin el filtro «subtitles» (sin libass), como el `ffmpeg` básico de Homebrew.

Opción A acordada con el usuario: el motor se detiene con un error claro que ofrece dos
salidas (instalar el FFmpeg completo o pedir el video sin subtítulos), y un plan sin
subtítulos funciona igual.
"""

import json

import pytest

from editorvideo import ffmpeg
from editorvideo.errores import ErrorEsperable
from editorvideo.previsualizar import previsualizar
from editorvideo.proyecto import Proyecto
from editorvideo.renderizar import renderizar
from editorvideo.seleccionar import seleccionar

pytestmark = pytest.mark.requiere_ffmpeg


@pytest.fixture
def analizado(proyecto_copia, ejecutar_cli):
    """Con transcripción (simulada): sin ella no hay frases y no se incrustaría nada."""
    resultado = ejecutar_cli("analizar", proyecto_copia, "--transcriptor", "simulado")
    assert resultado.returncode == 0, resultado.stderr
    return proyecto_copia


@pytest.fixture
def sin_subtitles(monkeypatch):
    real = ffmpeg.tiene_filtro
    monkeypatch.setattr(ffmpeg, "tiene_filtro", lambda nombre: nombre != "subtitles" and real(nombre))


def _comprobar_mensaje(error: ErrorEsperable):
    mensaje = error.mensaje
    assert "no puede incrustar subtítulos" in mensaje
    assert "libass" in mensaje
    assert "versión completa de FFmpeg" in mensaje  # salida 1
    assert "sin subtítulos" in mensaje  # salida 2
    assert error.detalle is None  # es un error previsto: no hace falta mirar el registro


def test_previsualizar_se_detiene_con_dos_salidas(analizado, sin_subtitles):
    with pytest.raises(ErrorEsperable) as error:
        previsualizar(Proyecto(analizado), "plan-a.v1.json")

    _comprobar_mensaje(error.value)
    assert not (analizado / "salida" / "propuestas" / "plan-a.mp4").exists()
    assert not any((analizado / "trabajo" / "temporal").glob("*")), "no deja temporales"


def test_renderizar_se_detiene_con_dos_salidas(analizado, sin_subtitles):
    proyecto = Proyecto(analizado)
    seleccionar(proyecto, "plan-a.v1.json", "tiktok", None, None, None)

    with pytest.raises(ErrorEsperable) as error:
        renderizar(proyecto)

    _comprobar_mensaje(error.value)
    assert not any((analizado / "salida" / "final").glob("*.mp4"))


def test_el_plan_sin_subtitulos_funciona(analizado, sin_subtitles):
    planes = analizado / "trabajo" / "planes"
    datos = json.loads((planes / "plan-a.v1.json").read_text(encoding="utf-8"))
    datos["version"] = 2
    datos["subtitulos"]["activado"] = False
    (planes / "plan-a.v2.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")

    destino, _, _ = previsualizar(Proyecto(analizado), "plan-a.v2.json")

    assert destino.is_file()
