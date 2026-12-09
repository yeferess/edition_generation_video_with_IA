"""Análisis del material (contracts/analizar.md; HU5; FR-011 a FR-016)."""

import hashlib
import json

import pytest

from editorvideo.esquemas.analisis import AnalisisClip
from editorvideo.proyecto import Proyecto

pytestmark = pytest.mark.requiere_ffmpeg

CLIPS = ["escena.mp4", "vertical.mp4", "mudo.mp4"]


def _hashes(carpeta):
    return {r: hashlib.sha256(r.read_bytes()).hexdigest() for r in carpeta.rglob("*") if r.is_file()}


def _analisis(proyecto, archivo) -> AnalisisClip:
    return AnalisisClip.model_validate_json(Proyecto(proyecto).ruta_analisis(archivo).read_bytes())


@pytest.fixture
def analizado(proyecto_copia, ejecutar_cli):
    antes = _hashes(proyecto_copia / "entrada")
    resultado = ejecutar_cli("analizar", proyecto_copia, "--transcriptor", "simulado")
    assert resultado.returncode == 0, resultado.stderr
    return proyecto_copia, resultado, antes


def test_un_json_valido_por_clip(analizado):
    proyecto, resultado, _ = analizado

    assert sorted(p.name for p in (proyecto / "trabajo" / "analisis").iterdir()) == sorted(f"{c}.json" for c in CLIPS)
    for archivo in CLIPS:
        analisis = _analisis(proyecto, archivo)
        assert analisis.archivo == archivo
        assert analisis.transcripcion.proveedor == "simulado"
    assert "Analizado: escena.mp4 (7,00 s, 2 escenas)" in resultado.stdout


def test_duracion_coincide_con_ffprobe(analizado, sondear):
    proyecto, _, _ = analizado

    for archivo in CLIPS:
        datos = sondear(proyecto / "entrada" / "originales" / archivo)
        assert _analisis(proyecto, archivo).duracion_s == pytest.approx(float(datos["format"]["duration"]), abs=0.05)


def test_corte_de_escena_en_4_segundos(analizado):
    proyecto, _, _ = analizado

    escenas = _analisis(proyecto, "escena.mp4").escenas

    assert len(escenas) == 2
    assert escenas[0].fin == pytest.approx(4.0, abs=0.2)
    assert escenas[0].inicio == 0.0
    assert escenas[-1].fin == pytest.approx(7.0, abs=0.01)
    assert len(_analisis(proyecto, "vertical.mp4").escenas) == 1


def test_clip_sin_audio(analizado):
    proyecto, _, _ = analizado

    mudo = _analisis(proyecto, "mudo.mp4")

    assert mudo.tiene_audio is False
    assert mudo.transcripcion.segmentos == []
    assert _analisis(proyecto, "escena.mp4").tiene_audio is True


def test_no_repite_el_trabajo_y_forzar_reanaliza(analizado, ejecutar_cli):
    proyecto, _, _ = analizado
    generado = {c: _analisis(proyecto, c).generado_en for c in CLIPS}

    segunda = ejecutar_cli("analizar", proyecto, "--transcriptor", "simulado")

    assert segunda.returncode == 0
    for archivo in CLIPS:
        assert f"Sin cambios: {archivo}" in segunda.stdout
        assert _analisis(proyecto, archivo).generado_en == generado[archivo]

    forzada = ejecutar_cli("analizar", proyecto, "--transcriptor", "simulado", "--forzar")

    assert forzada.returncode == 0
    assert "Analizado: escena.mp4" in forzada.stdout
    assert _analisis(proyecto, "escena.mp4").generado_en > generado["escena.mp4"]


def test_clip_modificado_se_reanaliza(analizado, ejecutar_cli):
    proyecto, _, _ = analizado
    clip = proyecto / "entrada" / "originales" / "vertical.mp4"
    clip.write_bytes(clip.read_bytes())  # mismo contenido, nueva fecha de modificación

    resultado = ejecutar_cli("analizar", proyecto, "--transcriptor", "simulado")

    assert "Analizado: vertical.mp4" in resultado.stdout
    assert "Sin cambios: escena.mp4" in resultado.stdout


def test_no_modifica_la_entrada(analizado):
    proyecto, _, antes = analizado

    assert _hashes(proyecto / "entrada") == antes


def test_archivo_ilegible_no_detiene_a_los_demas(proyecto_copia, ejecutar_cli):
    (proyecto_copia / "entrada" / "originales" / "roto.mp4").write_text("no soy un video", encoding="utf-8")

    resultado = ejecutar_cli("analizar", proyecto_copia, "--transcriptor", "simulado")

    assert resultado.returncode == 1
    assert "Error: no se pudo leer «roto.mp4» como video" in resultado.stderr
    assert "Traceback" not in resultado.stderr
    for archivo in CLIPS:
        assert Proyecto(proyecto_copia).ruta_analisis(archivo).is_file()
    assert not Proyecto(proyecto_copia).ruta_analisis("roto.mp4").exists()


def test_sin_clips(tmp_path, ejecutar_cli):
    proyecto = tmp_path / "Proyecto Ñandú"
    assert ejecutar_cli("crear-proyecto", proyecto).returncode == 0
    (proyecto / "entrada" / "originales" / "notas.txt").write_text("hola", encoding="utf-8")

    resultado = ejecutar_cli("analizar", proyecto, "--transcriptor", "simulado")

    assert resultado.returncode == 1
    assert "Error: no hay videos en entrada/originales/" in resultado.stderr


def test_sin_whisper_avisa_y_sigue(proyecto_copia, ejecutar_cli, tmp_path):
    """Sin el extra «local» (el venv de pruebas no lo tiene) se sigue sin transcripción."""
    pytest.importorskip("pydantic")
    try:
        import faster_whisper  # noqa: F401

        pytest.skip("faster-whisper está instalado en este entorno")
    except ImportError:
        pass

    resultado = ejecutar_cli("analizar", proyecto_copia, "--transcriptor", "whisper_local")

    assert resultado.returncode == 0, resultado.stderr
    assert (
        "Aviso: no hay transcriptor disponible (falta el extra «local»); "
        "se sigue sin transcripción ni subtítulos"
    ) in resultado.stdout
    datos = json.loads(Proyecto(proyecto_copia).ruta_analisis("escena.mp4").read_text(encoding="utf-8"))
    assert datos["transcripcion"] is None
    assert datos["aviso"]


def test_validar_usa_el_analisis(analizado, ejecutar_cli):
    proyecto, _, _ = analizado

    assert ejecutar_cli("validar", proyecto, "plan-a.v1.json").returncode == 0


def test_ayuda(ejecutar_cli):
    resultado = ejecutar_cli("analizar", "--help")

    assert resultado.stdout.startswith("uso: editorvideo analizar")
    assert "--transcriptor" in resultado.stdout and "--forzar" in resultado.stdout
    assert "usage:" not in resultado.stdout
