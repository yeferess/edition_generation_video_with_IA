"""Contrato de `editorvideo seleccionar` (contracts/seleccionar.md; data-model.md §3)."""

import json

import pytest

from editorvideo.esquemas.seleccion import Seleccion

pytestmark = pytest.mark.requiere_ffmpeg


def _leer(proyecto) -> Seleccion:
    return Seleccion.model_validate_json((proyecto / "trabajo" / "seleccion.json").read_bytes())


def test_escribe_la_seleccion_con_rellenar_por_defecto(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli("seleccionar", proyecto_copia, "plan-a.v1.json", "--perfil", "instagram_reel")

    assert resultado.returncode == 0, resultado.stderr
    assert "Selección guardada: plan-a v1, perfil instagram_reel, modo rellenar" in resultado.stdout
    assert "Aviso: el clip «escena.mp4» es horizontal y el perfil vertical" in resultado.stdout
    seleccion = _leer(proyecto_copia)
    assert (seleccion.plan_id, seleccion.plan_version, seleccion.perfil) == ("a", 1, "instagram_reel")
    assert seleccion.modo_encuadre == "rellenar"
    assert seleccion.ancho is None and seleccion.alto is None
    assert seleccion.elegido_en.tzinfo is not None


def test_personalizado_y_recortar(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli(
        "seleccionar", proyecto_copia, "plan-a.v1.json",
        "--perfil", "personalizado", "--ancho", "1280", "--alto", "720", "--modo-encuadre", "recortar",
    )

    assert resultado.returncode == 0, resultado.stderr
    seleccion = _leer(proyecto_copia)
    assert (seleccion.ancho, seleccion.alto, seleccion.modo_encuadre) == (1280, 720, "recortar")


def test_sobrescribe_la_seleccion_vigente(proyecto_copia, ejecutar_cli):
    assert ejecutar_cli("seleccionar", proyecto_copia, "plan-a.v1.json", "--perfil", "tiktok").returncode == 0
    assert ejecutar_cli("seleccionar", proyecto_copia, "plan-a.v1.json", "--perfil", "instagram_carrusel").returncode == 0

    assert _leer(proyecto_copia).perfil == "instagram_carrusel"


@pytest.mark.parametrize(
    "extra, mensaje",
    [
        (["--perfil", "youtube"], "perfil: «youtube» no existe"),
        (["--perfil", "personalizado", "--ancho", "1081", "--alto", "720"], "ancho: 1081 debe ser par y mayor que 0"),
    ],
)
def test_perfil_invalido_no_escribe_nada(proyecto_copia, ejecutar_cli, extra, mensaje):
    resultado = ejecutar_cli("seleccionar", proyecto_copia, "plan-a.v1.json", *extra)

    assert resultado.returncode == 1
    assert mensaje in resultado.stderr
    assert not (proyecto_copia / "trabajo" / "seleccion.json").exists()


def test_plan_invalido_no_escribe_nada(proyecto_copia, ejecutar_cli):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-b.v1.json"
    datos = json.loads((proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json").read_text(encoding="utf-8"))
    datos["id"] = "b"
    datos["clips"][0]["hasta"] = 9.0
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    resultado = ejecutar_cli("seleccionar", proyecto_copia, "plan-b.v1.json", "--perfil", "tiktok")

    assert resultado.returncode == 1
    assert "supera la duración del clip" in resultado.stderr
    assert not (proyecto_copia / "trabajo" / "seleccion.json").exists()


def test_plan_con_nombre_que_no_coincide(proyecto_copia, ejecutar_cli):
    """La selección guarda id y versión: el plan tiene que poder encontrarse por ese nombre."""
    origen = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"
    otro = proyecto_copia / "trabajo" / "planes" / "mi plan.json"
    otro.write_bytes(origen.read_bytes())

    resultado = ejecutar_cli("seleccionar", proyecto_copia, "mi plan.json", "--perfil", "tiktok")

    assert resultado.returncode == 1
    assert "plan-a.v1.json" in resultado.stderr
    assert not (proyecto_copia / "trabajo" / "seleccion.json").exists()


def test_perfil_obligatorio_y_ayuda(ejecutar_cli, proyecto_copia):
    assert ejecutar_cli("seleccionar", proyecto_copia, "plan-a.v1.json").returncode == 2

    ayuda = ejecutar_cli("seleccionar", "--help")
    assert ayuda.returncode == 0
    assert ayuda.stdout.startswith("uso: editorvideo seleccionar")
    assert "usage:" not in ayuda.stdout
