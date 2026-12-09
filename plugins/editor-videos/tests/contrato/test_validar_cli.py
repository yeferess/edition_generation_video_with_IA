"""Contrato de `editorvideo validar` (contracts/validar.md, HU6)."""

import json
from datetime import datetime, timezone

import pytest

pytestmark = pytest.mark.requiere_ffmpeg


def _plan(proyecto) -> dict:
    return json.loads((proyecto / "trabajo" / "planes" / "plan-a.v1.json").read_text(encoding="utf-8"))


def _escribir_plan(proyecto, datos, nombre):
    (proyecto / "trabajo" / "planes" / nombre).write_text(json.dumps(datos), encoding="utf-8")


def _seleccion(proyecto, **cambios):
    datos = {
        "version_esquema": 1, "plan_id": "a", "plan_version": 1, "perfil": "tiktok",
        "ancho": None, "alto": None, "modo_encuadre": "rellenar",
        "elegido_en": datetime.now(timezone.utc).isoformat(),
    }
    datos.update(cambios)
    (proyecto / "trabajo" / "seleccion.json").write_text(json.dumps(datos), encoding="utf-8")


def test_plan_valido(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli("validar", proyecto_copia, "plan-a.v1.json")

    assert resultado.returncode == 0, resultado.stderr
    assert "Plan válido: plan-a.v1.json (3 clips, 10,0 s)" in resultado.stdout
    assert "Aviso:" not in resultado.stdout


def test_plan_valido_por_ruta_con_aviso(proyecto_copia, ejecutar_cli):
    ruta = proyecto_copia / "trabajo" / "planes" / "plan-a.v1.json"

    resultado = ejecutar_cli("validar", proyecto_copia, ruta, "--perfil", "instagram_reel")

    assert resultado.returncode == 0, resultado.stderr
    assert "Plan válido: plan-a.v1.json" in resultado.stdout
    assert (
        "Aviso: el clip «escena.mp4» es horizontal y el perfil vertical; "
        "se ajustará rellenando el espacio con fondo desenfocado"
    ) in resultado.stdout


def test_plan_invalido_todos_los_errores(proyecto_copia, ejecutar_cli):
    datos = _plan(proyecto_copia)
    datos["clips"][0]["hasta"] = 9.0
    datos["clips"][1]["archivo"] = "x.mp4"
    _escribir_plan(proyecto_copia, datos, "plan-b.v1.json")

    resultado = ejecutar_cli("validar", proyecto_copia, "plan-b.v1.json")

    assert resultado.returncode == 1
    lineas = resultado.stderr.splitlines()
    assert "Error: clips[0].hasta (clip «escena.mp4»): 9,0 s supera la duración del clip (7,0 s)" in lineas
    assert "Error: clips[1].archivo: no existe el clip «x.mp4» en entrada/originales/" in lineas
    assert "Traceback" not in resultado.stderr


def test_campo_desconocido(proyecto_copia, ejecutar_cli):
    datos = _plan(proyecto_copia)
    datos["musica"] = {"pista_id": None}
    _escribir_plan(proyecto_copia, datos, "plan-b.v1.json")

    resultado = ejecutar_cli("validar", proyecto_copia, "plan-b.v1.json")

    assert resultado.returncode == 1
    assert "campo desconocido «musica»" in resultado.stderr


def test_json_mal_formado(proyecto_copia, ejecutar_cli):
    (proyecto_copia / "trabajo" / "planes" / "plan-b.v1.json").write_text("{\n  \"id\": \n", encoding="utf-8")

    resultado = ejecutar_cli("validar", proyecto_copia, "plan-b.v1.json")

    assert resultado.returncode == 1
    assert "Error: plan-b.v1.json línea " in resultado.stderr
    assert "Traceback" not in resultado.stderr


def test_plan_inexistente(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli("validar", proyecto_copia, "plan-z.v1.json")

    assert resultado.returncode == 1
    assert "no existe el plan «plan-z.v1.json»" in resultado.stderr


def test_perfil_invalido(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli("validar", proyecto_copia, "plan-a.v1.json", "--perfil", "youtube")

    assert resultado.returncode == 1
    assert "Error: perfil: «youtube» no existe; perfiles disponibles: " in resultado.stderr


def test_personalizado_impar(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli(
        "validar", proyecto_copia, "plan-a.v1.json", "--perfil", "personalizado", "--ancho", "1081", "--alto", "1920"
    )

    assert resultado.returncode == 1
    assert "Error: ancho: 1081 debe ser par y mayor que 0" in resultado.stderr


def test_modo_seleccion(proyecto_copia, ejecutar_cli):
    _seleccion(proyecto_copia)

    resultado = ejecutar_cli("validar", proyecto_copia, "--seleccion")

    assert resultado.returncode == 0, resultado.stderr
    assert "Plan válido: plan-a.v1.json" in resultado.stdout


def test_seleccion_apunta_a_plan_inexistente(proyecto_copia, ejecutar_cli):
    _seleccion(proyecto_copia, plan_version=2)

    resultado = ejecutar_cli("validar", proyecto_copia, "--seleccion")

    assert resultado.returncode == 1
    assert "plan-a.v2.json" in resultado.stderr


def test_seleccion_invalida(proyecto_copia, ejecutar_cli):
    _seleccion(proyecto_copia, perfil="personalizado", ancho=1081, alto=1920)

    resultado = ejecutar_cli("validar", proyecto_copia, "--seleccion")

    assert resultado.returncode == 1
    assert "1081 debe ser par y mayor que 0" in resultado.stderr


def test_sin_seleccion(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli("validar", proyecto_copia, "--seleccion")

    assert resultado.returncode == 1
    assert "no hay selección guardada" in resultado.stderr


def test_plan_y_seleccion_a_la_vez_es_uso_incorrecto(proyecto_copia, ejecutar_cli):
    resultado = ejecutar_cli("validar", proyecto_copia, "plan-a.v1.json", "--seleccion")

    assert resultado.returncode == 2


def test_ayuda_en_espanol(ejecutar_cli):
    resultado = ejecutar_cli("validar", "--help")

    assert resultado.returncode == 0
    assert resultado.stdout.startswith("uso: editorvideo validar")
    for texto in ("--perfil", "--ancho", "--alto", "--modo-encuadre", "--seleccion"):
        assert texto in resultado.stdout
    assert "usage:" not in resultado.stdout
    assert "show this help" not in resultado.stdout
