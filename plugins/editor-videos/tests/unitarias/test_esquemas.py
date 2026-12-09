"""Esquemas de data-model.md §1–§5 y traducción de errores al español (research R2)."""

import copy
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from editorvideo.errores import traducir_errores_pydantic
from editorvideo.esquemas.analisis import AnalisisClip
from editorvideo.esquemas.perfiles import PerfilExportacion
from editorvideo.esquemas.plan import PlanEdicion
from editorvideo.esquemas.seleccion import Seleccion

AHORA = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc).isoformat()

ANALISIS = {
    "version_esquema": 1,
    "archivo": "escena.mp4",
    "duracion_s": 7.0,
    "fps": 30.0,
    "ancho": 1280,
    "alto": 720,
    "tiene_audio": True,
    "transcripcion": {
        "proveedor": "simulado",
        "idioma": "es",
        "segmentos": [
            {
                "inicio": 0.5,
                "fin": 2.5,
                "texto": "Hola, esta es una prueba.",
                "palabras": [{"inicio": 0.5, "fin": 0.9, "texto": "Hola", "confianza": 0.9}],
            }
        ],
    },
    "escenas": [{"inicio": 0.0, "fin": 4.0}, {"inicio": 4.0, "fin": 7.0}],
    "aviso": None,
    "huella": {"tamano_bytes": 1234, "modificado_ns": 5678},
    "generado_en": AHORA,
}

PLAN = {
    "version_esquema": 1,
    "id": "a",
    "version": 1,
    "basado_en": None,
    "titulo": "Plan de prueba",
    "enfoque": "Directo al grano.",
    "justificacion": None,
    "duracion_objetivo_s": 10,
    "clips": [
        {"archivo": "escena.mp4", "desde": 1.0, "hasta": 6.0, "origen": "manual", "nota": None},
        {"archivo": "vertical.mp4", "desde": 0.0, "hasta": 3.0},
    ],
    "subtitulos": {"activado": True, "modo": "frase"},
    "renderizador": "ffmpeg",
}

SELECCION = {
    "version_esquema": 1,
    "plan_id": "a",
    "plan_version": 1,
    "perfil": "instagram_reel",
    "ancho": None,
    "alto": None,
    "modo_encuadre": "rellenar",
    "elegido_en": AHORA,
}

PERFIL = {
    "ancho": 1080,
    "alto": 1920,
    "fps": 30,
    "codec_video": "h264",
    "pix_fmt": "yuv420p",
    "codec_audio": "aac",
    "audio_kbps": 192,
    "audio_hz": 48000,
    "faststart": True,
}


def con(base: dict, ruta: str, valor) -> dict:
    """Copia de `base` con `ruta` (p. ej. 'clips.0.desde') cambiada; valor=... borra la clave."""
    datos = copy.deepcopy(base)
    partes = ruta.split(".")
    destino = datos
    for parte in partes[:-1]:
        destino = destino[int(parte)] if parte.isdigit() else destino[parte]
    clave = int(partes[-1]) if partes[-1].isdigit() else partes[-1]
    if valor is ...:
        del destino[clave]
    else:
        destino[clave] = valor
    return datos


# --- Válidos -----------------------------------------------------------------


def test_documentos_validos():
    assert AnalisisClip.model_validate(ANALISIS).duracion_s == 7.0
    plan = PlanEdicion.model_validate(PLAN)
    assert plan.clips[1].origen == "manual"
    assert Seleccion.model_validate(SELECCION).modo_encuadre == "rellenar"
    assert PerfilExportacion.model_validate(PERFIL).fps == 30


def test_valores_por_defecto():
    plan = PlanEdicion.model_validate(con(con(PLAN, "subtitulos", ...), "renderizador", ...))
    assert plan.subtitulos.activado is False
    assert plan.renderizador == "ffmpeg"
    seleccion = Seleccion.model_validate(con(SELECCION, "modo_encuadre", ...))
    assert seleccion.modo_encuadre == "rellenar"


def test_analisis_sin_audio_y_sin_transcriptor():
    sin_audio = con(con(ANALISIS, "tiene_audio", False), "transcripcion.segmentos", [])
    assert AnalisisClip.model_validate(sin_audio).transcripcion.segmentos == []
    sin_transcriptor = con(con(ANALISIS, "transcripcion", None), "aviso", "no hay transcriptor disponible")
    assert AnalisisClip.model_validate(sin_transcriptor).transcripcion is None


def test_perfil_personalizado_sin_dimensiones():
    perfil = PerfilExportacion.model_validate(con(con(PERFIL, "ancho", None), "alto", None))
    assert perfil.ancho is None and perfil.alto is None


# --- Inválidos ---------------------------------------------------------------

INVALIDOS = [
    # AnalisisClip (data-model.md §1)
    (AnalisisClip, ANALISIS, "version_esquema", 2),
    (AnalisisClip, ANALISIS, "archivo", ""),
    (AnalisisClip, ANALISIS, "duracion_s", 0),
    (AnalisisClip, ANALISIS, "fps", 0),
    (AnalisisClip, ANALISIS, "ancho", 0),
    (AnalisisClip, ANALISIS, "alto", -1),
    (AnalisisClip, ANALISIS, "escenas", []),
    (AnalisisClip, ANALISIS, "escenas", [{"inicio": 0.0, "fin": 3.0}]),
    (AnalisisClip, ANALISIS, "escenas.1.inicio", 5.0),
    (AnalisisClip, ANALISIS, "huella.tamano_bytes", -1),
    (AnalisisClip, ANALISIS, "huella", ...),
    (AnalisisClip, ANALISIS, "generado_en", "2026-12-07T10:00:00"),
    (AnalisisClip, ANALISIS, "transcripcion.proveedor", "otro"),
    (AnalisisClip, ANALISIS, "transcripcion.idioma", ""),
    (AnalisisClip, ANALISIS, "transcripcion.segmentos.0.texto", ""),
    (AnalisisClip, ANALISIS, "transcripcion.segmentos.0.fin", 0.4),
    (AnalisisClip, ANALISIS, "transcripcion.segmentos.0.fin", 9.0),
    (AnalisisClip, ANALISIS, "transcripcion.segmentos.0.palabras.0.confianza", 1.5),
    (AnalisisClip, ANALISIS, "transcripcion.segmentos.0.palabras.0.fin", 0.1),
    (AnalisisClip, ANALISIS, "otro_campo", 1),
    # PlanEdicion, TramoClip y Subtitulos (data-model.md §2)
    (PlanEdicion, PLAN, "version_esquema", 2),
    (PlanEdicion, PLAN, "id", "A"),
    (PlanEdicion, PLAN, "id", ""),
    (PlanEdicion, PLAN, "id", "x" * 21),
    (PlanEdicion, PLAN, "version", 0),
    (PlanEdicion, PLAN, "basado_en", 1),
    (PlanEdicion, PLAN, "titulo", ""),
    (PlanEdicion, PLAN, "duracion_objetivo_s", 0),
    (PlanEdicion, PLAN, "clips", []),
    (PlanEdicion, PLAN, "clips.0.archivo", ""),
    (PlanEdicion, PLAN, "clips.0.archivo", "../fuera.mp4"),
    (PlanEdicion, PLAN, "clips.0.desde", -0.5),
    (PlanEdicion, PLAN, "clips.0.origen", "automatico"),
    (PlanEdicion, PLAN, "subtitulos.modo", "palabra"),
    (PlanEdicion, PLAN, "renderizador", "hyperframes"),
    (PlanEdicion, PLAN, "musica", {"pista_id": None}),
    # Seleccion (data-model.md §3)
    (Seleccion, SELECCION, "version_esquema", 2),
    (Seleccion, SELECCION, "plan_id", "A"),
    (Seleccion, SELECCION, "plan_version", 0),
    (Seleccion, SELECCION, "perfil", ""),
    (Seleccion, SELECCION, "ancho", 1080),
    (Seleccion, SELECCION, "modo_encuadre", "estirar"),
    (Seleccion, SELECCION, "elegido_en", "ayer"),
    # PerfilExportacion (data-model.md §4)
    (PerfilExportacion, PERFIL, "ancho", 1081),
    (PerfilExportacion, PERFIL, "alto", None),
    (PerfilExportacion, PERFIL, "fps", 0),
    (PerfilExportacion, PERFIL, "codec_video", "h265"),
    (PerfilExportacion, PERFIL, "pix_fmt", "yuv444p"),
    (PerfilExportacion, PERFIL, "codec_audio", "mp3"),
    (PerfilExportacion, PERFIL, "audio_kbps", 0),
    (PerfilExportacion, PERFIL, "audio_hz", 0),
]


@pytest.mark.parametrize(
    "modelo, base, ruta, valor",
    INVALIDOS,
    ids=[f"{m.__name__}.{r}={v!r}"[:60] for m, _, r, v in INVALIDOS],
)
def test_rechaza_valores_invalidos(modelo, base, ruta, valor):
    with pytest.raises(ValidationError):
        modelo.model_validate(con(base, ruta, valor))


@pytest.mark.parametrize(
    "ancho, alto",
    [(None, None), (1081, 1920), (1080, 0), (-2, 1920), (1080, None)],
)
def test_seleccion_personalizada_exige_dimensiones_pares_y_positivas(ancho, alto):
    datos = con(con(con(SELECCION, "perfil", "personalizado"), "ancho", ancho), "alto", alto)
    with pytest.raises(ValidationError):
        Seleccion.model_validate(datos)


def test_seleccion_personalizada_valida():
    datos = con(con(con(SELECCION, "perfil", "personalizado"), "ancho", 1280), "alto", 720)
    assert Seleccion.model_validate(datos).ancho == 1280


# --- Traducción de errores (research R2) --------------------------------------


def _lineas(modelo, datos):
    with pytest.raises(ValidationError) as error:
        modelo.model_validate(datos)
    return traducir_errores_pydantic(error.value, datos)


def test_error_nombra_campo_y_clip():
    lineas = _lineas(PlanEdicion, con(PLAN, "clips.1.desde", -1))
    assert len(lineas) == 1
    assert lineas[0].startswith("clips[1].desde (clip «vertical.mp4»): ")
    assert lineas[0].endswith("debe ser mayor o igual que 0")


def test_campo_desconocido_en_espanol():
    lineas = _lineas(PlanEdicion, con(PLAN, "musica", {}))
    assert lineas == ["musica: campo desconocido «musica»"]


def test_campo_obligatorio_en_espanol():
    lineas = _lineas(PlanEdicion, con(PLAN, "titulo", ...))
    assert lineas == ["titulo: es obligatorio"]


def test_se_informan_todos_los_errores():
    datos = con(con(PLAN, "id", "A"), "clips.0.origen", "otro")
    lineas = _lineas(PlanEdicion, datos)
    assert len(lineas) == 2
    assert any(linea.startswith("id: ") for linea in lineas)
    assert any(linea.startswith("clips[0].origen (clip «escena.mp4»): ") for linea in lineas)


def test_mensajes_sin_ingles():
    datos = con(con(con(SELECCION, "perfil", "personalizado"), "ancho", 1081), "alto", 1920)
    lineas = _lineas(Seleccion, datos)
    assert lineas == ["ancho: 1081 debe ser par y mayor que 0"]
    for linea in _lineas(PlanEdicion, con(PLAN, "renderizador", "hyperframes")):
        assert "Input should" not in linea
        assert "Value error" not in linea
