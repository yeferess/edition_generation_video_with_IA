"""Configuración del plugin y de la empresa (data-model.md §4–§6)."""

import pytest

from editorvideo import configuracion
from editorvideo.errores import ErrorEsperable


def test_perfiles_y_dimensiones():
    perfiles = configuracion.cargar_perfiles()

    assert set(perfiles) == {"instagram_reel", "instagram_carrusel", "tiktok", "personalizado"}
    assert (perfiles["instagram_reel"].ancho, perfiles["instagram_reel"].alto) == (1080, 1920)
    assert (perfiles["instagram_carrusel"].ancho, perfiles["instagram_carrusel"].alto) == (1080, 1350)
    assert (perfiles["tiktok"].ancho, perfiles["tiktok"].alto) == (1080, 1920)
    assert perfiles["personalizado"].ancho is None
    assert perfiles["personalizado"].alto is None
    for perfil in perfiles.values():
        assert perfil.fps == 30
        assert (perfil.codec_video, perfil.pix_fmt, perfil.codec_audio) == ("h264", "yuv420p", "aac")
        assert perfil.faststart is True


def test_modelos_por_defecto_whisper_local():
    modelos = configuracion.cargar_modelos()

    assert modelos.transcripcion.proveedor == "whisper_local"
    assert modelos.transcripcion.modelo == "small"
    assert modelos.transcripcion.dispositivo == "cpu"
    assert modelos.transcripcion.idioma == "es"


def test_loudness_por_defecto_sin_empresa(tmp_path):
    assert configuracion.loudness_objetivo(tmp_path) == -14.0


def test_loudness_de_la_empresa(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "empresa.yaml").write_text(
        "marca: Ñandú\nloudness_objetivo_lufs: -16\n", encoding="utf-8"
    )
    assert configuracion.loudness_objetivo(tmp_path) == -16.0


def test_empresa_sin_loudness_usa_el_predeterminado(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "empresa.yaml").write_text("marca: Ñandú\n", encoding="utf-8")
    assert configuracion.loudness_objetivo(tmp_path) == -14.0


@pytest.mark.parametrize("contenido", ["loudness_objetivo_lufs: fuerte\n", "a: [sin cerrar\n"])
def test_empresa_invalida_da_error_en_espanol(tmp_path, contenido):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "empresa.yaml").write_text(contenido, encoding="utf-8")

    with pytest.raises(ErrorEsperable) as error:
        configuracion.loudness_objetivo(tmp_path)

    assert "empresa.yaml" in error.value.mensaje


def test_raiz_del_plugin_por_variable_de_entorno(tmp_path, monkeypatch):
    monkeypatch.setenv("EDITORVIDEO_RAIZ_PLUGIN", str(tmp_path))

    with pytest.raises(ErrorEsperable) as error:
        configuracion.raiz_plugin()

    assert "configuración del plugin" in error.value.mensaje


def test_raiz_del_plugin_guardada_por_el_instalador(tmp_path, monkeypatch):
    """Instalado en un venv, el paquete lee la raíz del plugin de `_raiz_plugin.txt`."""
    from editorvideo.configuracion import raiz_plugin

    verdadera = raiz_plugin()
    paquete = tmp_path / "site-packages" / "editorvideo"
    paquete.mkdir(parents=True)
    (paquete / "_raiz_plugin.txt").write_text(f"{verdadera}\n", encoding="utf-8")
    monkeypatch.delenv("EDITORVIDEO_RAIZ_PLUGIN", raising=False)
    monkeypatch.setattr(configuracion, "__file__", str(paquete / "configuracion.py"))

    assert configuracion.raiz_plugin() == verdadera
