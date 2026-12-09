"""Reglas de validación del plan y del perfil (data-model.md §2 y §3; FR-017, FR-018, FR-019)."""

import hashlib
import json

import pytest

from editorvideo.errores import ErrorEsperable
from editorvideo.proyecto import Proyecto
from editorvideo.validar import validar_plan

pytestmark = pytest.mark.requiere_ffmpeg


def _plan(proyecto) -> dict:
    return json.loads((proyecto / "trabajo" / "planes" / "plan-a.v1.json").read_text(encoding="utf-8"))


def _escribir(proyecto, datos, nombre="plan-b.v1.json"):
    ruta = proyecto / "trabajo" / "planes" / nombre
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


def _errores(proyecto, ruta, **perfil) -> list[str]:
    with pytest.raises(ErrorEsperable) as error:
        validar_plan(Proyecto(proyecto), ruta, **perfil)
    return error.value.mensaje.splitlines()


def test_plan_de_ejemplo_valido(proyecto_copia):
    plan, avisos = validar_plan(Proyecto(proyecto_copia), proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json")

    assert len(plan.clips) == 3
    assert avisos == []


def test_clip_inexistente(proyecto_copia):
    datos = _plan(proyecto_copia)
    datos["clips"][1]["archivo"] = "toma 2.mp4"

    assert _errores(proyecto_copia, _escribir(proyecto_copia, datos)) == [
        "clips[1].archivo: no existe el clip «toma 2.mp4» en entrada/originales/"
    ]


@pytest.mark.parametrize("hasta", [3.0, 2.0])
def test_hasta_no_mayor_que_desde(proyecto_copia, hasta):
    datos = _plan(proyecto_copia)
    datos["clips"][0]["desde"] = 3.0
    datos["clips"][0]["hasta"] = hasta

    assert _errores(proyecto_copia, _escribir(proyecto_copia, datos)) == [
        "clips[0].hasta (clip «escena.mp4»): debe ser mayor que desde (3,0 s)"
    ]


def test_hasta_supera_la_duracion(proyecto_copia):
    datos = _plan(proyecto_copia)
    datos["clips"][0]["hasta"] = 9.0

    assert _errores(proyecto_copia, _escribir(proyecto_copia, datos)) == [
        "clips[0].hasta (clip «escena.mp4»): 9,0 s supera la duración del clip (7,0 s)"
    ]


def test_hasta_igual_a_la_duracion_es_valido(proyecto_copia):
    datos = _plan(proyecto_copia)
    datos["clips"][0]["hasta"] = 7.0

    plan, _ = validar_plan(Proyecto(proyecto_copia), _escribir(proyecto_copia, datos))
    assert plan.clips[0].hasta == 7.0


def test_perfil_inexistente(proyecto_copia):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"

    lineas = _errores(proyecto_copia, ruta, perfil="youtube")

    assert lineas == [
        "perfil: «youtube» no existe; perfiles disponibles: "
        "instagram_reel, instagram_carrusel, tiktok, personalizado"
    ]


@pytest.mark.parametrize(
    "ancho, alto, esperado",
    [
        (1081, 1920, ["ancho: 1081 debe ser par y mayor que 0"]),
        (1080, 0, ["alto: 0 debe ser par y mayor que 0"]),
        (-2, 1919, ["ancho: -2 debe ser par y mayor que 0", "alto: 1919 debe ser par y mayor que 0"]),
        (None, 720, ["ancho: es obligatorio con el perfil personalizado"]),
    ],
)
def test_personalizado_invalido(proyecto_copia, ancho, alto, esperado):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"

    assert _errores(proyecto_copia, ruta, perfil="personalizado", ancho=ancho, alto=alto) == esperado


def test_ancho_sin_personalizado(proyecto_copia):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"

    lineas = _errores(proyecto_copia, ruta, perfil="tiktok", ancho=1080)

    assert lineas == ["ancho: solo se acepta con el perfil personalizado"]


def test_se_informan_todos_los_errores(proyecto_copia):
    datos = _plan(proyecto_copia)
    datos["clips"][0]["hasta"] = 9.0
    datos["clips"][1]["archivo"] = "no existe.mp4"
    datos["clips"][2]["desde"] = 2.0

    lineas = _errores(proyecto_copia, _escribir(proyecto_copia, datos), perfil="youtube")

    assert len(lineas) == 4
    assert any(linea.startswith("perfil: ") for linea in lineas)
    assert any(linea.startswith("clips[0].hasta") for linea in lineas)
    assert any(linea.startswith("clips[1].archivo") for linea in lineas)
    assert any(linea.startswith("clips[2].hasta") for linea in lineas)


def test_errores_de_esquema_con_errores_de_perfil(proyecto_copia):
    datos = _plan(proyecto_copia)
    datos["musica"] = {}

    lineas = _errores(proyecto_copia, _escribir(proyecto_copia, datos), perfil="youtube")

    assert "musica: campo desconocido «musica»" in lineas
    assert any(linea.startswith("perfil: ") for linea in lineas)


def test_validar_no_modifica_el_plan(proyecto_copia):
    datos = _plan(proyecto_copia)
    datos["clips"][0]["hasta"] = 9.0
    invalido = _escribir(proyecto_copia, datos)
    valido = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"
    antes = {r: hashlib.sha256(r.read_bytes()).hexdigest() for r in (invalido, valido)}
    fechas = {r: r.stat().st_mtime_ns for r in (invalido, valido)}

    validar_plan(Proyecto(proyecto_copia), valido, perfil="instagram_reel")
    with pytest.raises(ErrorEsperable):
        validar_plan(Proyecto(proyecto_copia), invalido)

    for ruta in (invalido, valido):
        assert hashlib.sha256(ruta.read_bytes()).hexdigest() == antes[ruta]
        assert ruta.stat().st_mtime_ns == fechas[ruta]


def test_aviso_de_orientacion(proyecto_copia):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"

    _, avisos = validar_plan(Proyecto(proyecto_copia), ruta, perfil="instagram_reel")

    assert "el clip «escena.mp4» es horizontal y el perfil vertical; se ajustará rellenando el espacio con fondo desenfocado" in avisos
    assert "el clip «mudo.mp4» es horizontal y el perfil vertical; se ajustará rellenando el espacio con fondo desenfocado" in avisos
    assert not any("vertical.mp4" in aviso for aviso in avisos)


def test_aviso_en_perfil_horizontal(proyecto_copia):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"

    _, avisos = validar_plan(Proyecto(proyecto_copia), ruta, perfil="personalizado", ancho=1280, alto=720)

    assert avisos == [
        "el clip «vertical.mp4» es vertical y el perfil horizontal; se ajustará rellenando el espacio con fondo desenfocado"
    ]


def test_usa_la_duracion_del_analisis_vigente(proyecto_copia):
    """Con un análisis vigente (misma huella) la duración sale de ahí y no de ffprobe."""
    from datetime import datetime, timezone

    clip = proyecto_copia / "entrada" / "originales" / "escena.mp4"
    estado = clip.stat()
    analisis = {
        "version_esquema": 1, "archivo": "escena.mp4", "duracion_s": 5.0, "fps": 30.0,
        "ancho": 1280, "alto": 720, "tiene_audio": True, "transcripcion": None,
        "escenas": [{"inicio": 0.0, "fin": 5.0}], "aviso": None,
        "huella": {"tamano_bytes": estado.st_size, "modificado_ns": estado.st_mtime_ns},
        "generado_en": datetime.now(timezone.utc).isoformat(),
    }
    destino = Proyecto(proyecto_copia).ruta_analisis("escena.mp4")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(analisis), encoding="utf-8")

    lineas = _errores(proyecto_copia, proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json")

    assert lineas == ["clips[0].hasta (clip «escena.mp4»): 6,0 s supera la duración del clip (5,0 s)"]


def test_plan_json_mal_formado(proyecto_copia):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-c.v1.json"
    ruta.write_text('{\n  "id": "c",\n  "version": 1,\n  "clips": [,]\n}\n', encoding="utf-8")

    lineas = _errores(proyecto_copia, ruta)

    assert len(lineas) == 1
    assert lineas[0].startswith("plan-c.v1.json línea 4: ")
    assert "Expecting" not in lineas[0]
