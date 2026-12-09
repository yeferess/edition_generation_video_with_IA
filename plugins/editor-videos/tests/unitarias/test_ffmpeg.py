"""Localización y ejecución de FFmpeg (research R4; principio I: solo ffmpeg.py ejecuta FFmpeg)."""

import subprocess

import pytest

from editorvideo import ffmpeg
from editorvideo.errores import ErrorEsperable


def test_sin_ffmpeg_en_el_path_da_error_en_espanol(monkeypatch):
    monkeypatch.setenv("PATH", "")

    with pytest.raises(ErrorEsperable) as error:
        ffmpeg.localizar("ffmpeg")

    assert "no se encontró ffmpeg" in error.value.mensaje
    assert "verificación del entorno" in error.value.mensaje


def test_ejecutar_usa_lista_de_argumentos_sin_shell(monkeypatch, tmp_path):
    llamadas = []

    def falso_run(comando, **opciones):
        llamadas.append((comando, opciones))
        return subprocess.CompletedProcess(comando, 0, stdout="", stderr="todo bien")

    monkeypatch.setattr(ffmpeg.shutil, "which", lambda programa: f"/falso/{programa}")
    monkeypatch.setattr(ffmpeg.subprocess, "run", falso_run)

    stderr = ffmpeg.ejecutar(["-i", tmp_path / "entrada con espacios.mp4", "salida.mp4"], cwd=tmp_path)

    comando, opciones = llamadas[0]
    assert isinstance(comando, list)
    assert comando[0] == "/falso/ffmpeg"
    assert str(tmp_path / "entrada con espacios.mp4") in comando
    assert opciones.get("shell", False) is False
    assert opciones["cwd"] == tmp_path
    assert stderr == "todo bien"


def test_ejecutar_rechaza_una_cadena(monkeypatch):
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda programa: f"/falso/{programa}")
    with pytest.raises(TypeError):
        ffmpeg.ejecutar("-i entrada.mp4 salida.mp4")


def test_fallo_de_ffmpeg_es_error_esperable_con_detalle(monkeypatch):
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda programa: f"/falso/{programa}")
    monkeypatch.setattr(
        ffmpeg.subprocess,
        "run",
        lambda comando, **o: subprocess.CompletedProcess(comando, 1, stdout="", stderr="Invalid data found"),
    )

    with pytest.raises(ErrorEsperable) as error:
        ffmpeg.ejecutar(["-i", "x.mp4", "y.mp4"])

    assert "Invalid data found" not in error.value.mensaje
    assert "Invalid data found" in error.value.detalle


@pytest.mark.requiere_ffmpeg
def test_sondear_clip_generado_en_ruta_con_acentos(tmp_path):
    carpeta = tmp_path / "Mis Videos" / "Carpeta Ñandú"
    carpeta.mkdir(parents=True)
    clip = carpeta / "clip de prueba ñ.mp4"
    ffmpeg.ejecutar(
        [
            "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=1",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-y", clip,
        ]
    )

    datos = ffmpeg.sondear(clip)

    assert datos["duracion_s"] == pytest.approx(1.0, abs=0.1)
    assert (datos["ancho"], datos["alto"]) == (320, 240)
    assert datos["fps"] == pytest.approx(25.0)
    assert datos["tiene_audio"] is True


@pytest.mark.requiere_ffmpeg
def test_sondear_archivo_que_no_es_video(tmp_path):
    falso = tmp_path / "no es video.mp4"
    falso.write_text("hola", encoding="utf-8")

    with pytest.raises(ErrorEsperable) as error:
        ffmpeg.sondear(falso)

    assert "no se pudo leer «no es video.mp4» como video" in error.value.mensaje
