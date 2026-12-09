"""Proveedores de transcripción y su elección (research R11; principio III)."""

import builtins

import pytest

from editorvideo.esquemas.analisis import Transcripcion
from editorvideo.proveedores import registro
from editorvideo.proveedores.simulado import TranscriptorSimulado


def test_simulado_es_fijo_y_valido():
    transcriptor = TranscriptorSimulado()

    primera = transcriptor.transcribir("escena.mp4", "es", duracion_s=7.0, tiene_audio=True)
    segunda = transcriptor.transcribir("escena.mp4", "es", duracion_s=7.0, tiene_audio=True)

    assert isinstance(primera, Transcripcion)
    assert primera == segunda
    assert primera.proveedor == "simulado"
    assert primera.idioma == "es"
    assert primera.segmentos
    assert all(0 <= s.inicio < s.fin <= 7.0 for s in primera.segmentos)


def test_simulado_depende_del_nombre_y_respeta_la_duracion():
    transcriptor = TranscriptorSimulado()

    escena = transcriptor.transcribir("escena.mp4", "es", duracion_s=7.0, tiene_audio=True)
    corto = transcriptor.transcribir("toma ñandú 1.mp4", "es", duracion_s=0.8, tiene_audio=True)

    assert [s.texto for s in escena.segmentos] != [s.texto for s in corto.segmentos]
    assert all(s.fin <= 0.8 for s in corto.segmentos)


def test_clip_sin_audio_da_segmentos_vacios():
    transcripcion = TranscriptorSimulado().transcribir("mudo.mp4", "es", duracion_s=3.0, tiene_audio=False)

    assert transcripcion.segmentos == []


def test_prioridad_argumento_sobre_configuracion():
    transcriptor, aviso = registro.elegir("simulado")

    assert isinstance(transcriptor, TranscriptorSimulado)
    assert aviso is None


def test_sin_argumento_usa_modelos_yaml(monkeypatch):
    from editorvideo.configuracion import ConfiguracionModelos

    configuracion = ConfiguracionModelos.model_validate(
        {"transcripcion": {"proveedor": "simulado", "modelo": "small", "dispositivo": "cpu", "idioma": "es"}}
    )
    monkeypatch.setattr(registro, "cargar_modelos", lambda: configuracion)

    transcriptor, aviso = registro.elegir(None)

    assert isinstance(transcriptor, TranscriptorSimulado)
    assert aviso is None


def test_whisper_local_no_instalado_avisa_y_sigue(monkeypatch):
    importar = builtins.__import__

    def sin_faster_whisper(nombre, *args, **kwargs):
        if nombre == "faster_whisper" or nombre.startswith("faster_whisper."):
            raise ImportError("No module named 'faster_whisper'")
        return importar(nombre, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", sin_faster_whisper)

    transcriptor, aviso = registro.elegir("whisper_local")

    assert transcriptor is None
    assert aviso == "no hay transcriptor disponible (falta el extra «local»); se sigue sin transcripción ni subtítulos"


def test_whisper_local_sin_carpeta_de_datos(monkeypatch):
    from editorvideo.proveedores import whisper_local

    monkeypatch.delenv("CLAUDE_PLUGIN_DATA", raising=False)
    monkeypatch.setattr(whisper_local, "_paquete_instalado", lambda: True)

    transcriptor, aviso = registro.elegir("whisper_local")

    assert transcriptor is None
    assert "CLAUDE_PLUGIN_DATA" in aviso
    assert aviso.endswith("se sigue sin transcripción ni subtítulos")


def test_proveedor_desconocido():
    from editorvideo.errores import ErrorEsperable

    with pytest.raises(ErrorEsperable):
        registro.elegir("openai")
