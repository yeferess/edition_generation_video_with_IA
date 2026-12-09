"""Rutas con espacios y acentos en todo el recorrido (principio IV; FR-030; riesgo 4: `.ass` en cwd)."""

import json
import shutil

import pytest

pytestmark = pytest.mark.requiere_ffmpeg

NOMBRES = {"escena.mp4": "toma ñandú 1.mp4", "vertical.mp4": "Entrevista Ñandú.mp4", "mudo.mp4": "plano sin sonido (b-roll).mp4"}


def test_recorrido_con_espacios_y_acentos(proyecto_prueba, tmp_path, ejecutar_cli, sondear):
    proyecto = tmp_path / "Mis Videos" / "Edición Ñandú — prueba"

    def paso(*args):
        resultado = ejecutar_cli(*args)
        assert resultado.returncode == 0, f"{args[0]}: {resultado.stderr}"
        assert "Traceback" not in resultado.stdout + resultado.stderr
        return resultado.stdout

    paso("crear-proyecto", proyecto)
    for original, nuevo in NOMBRES.items():
        shutil.copy2(proyecto_prueba / "entrada" / "originales" / original, proyecto / "entrada" / "originales" / nuevo)
    plan = {
        "version_esquema": 1, "id": "a", "version": 1, "titulo": "Prueba con acentos: ¿funciona? ¡Sí!",
        "clips": [
            {"archivo": "toma ñandú 1.mp4", "desde": 1.0, "hasta": 4.0},
            {"archivo": "Entrevista Ñandú.mp4", "desde": 0.0, "hasta": 3.0},
            {"archivo": "plano sin sonido (b-roll).mp4", "desde": 0.0, "hasta": 1.5},
        ],
        "subtitulos": {"activado": True, "modo": "frase"},
    }
    (proyecto / "trabajo" / "planes").mkdir(parents=True, exist_ok=True)
    (proyecto / "trabajo" / "planes" / "plan-a.v1.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    salida = paso("analizar", proyecto, "--transcriptor", "simulado")
    for nuevo in NOMBRES.values():
        assert f"Analizado: {nuevo}" in salida
        assert (proyecto / "trabajo" / "analisis" / f"{nuevo}.json").is_file()
    paso("validar", proyecto, "plan-a.v1.json")
    paso("seleccionar", proyecto, "plan-a.v1.json", "--perfil", "tiktok")
    salida = paso("previsualizar", proyecto, "plan-a.v1.json")
    assert "Aviso: no hay transcripción" not in salida  # los subtítulos se incrustaron
    salida = paso("renderizar", proyecto)
    assert "Aviso: no hay transcripción" not in salida

    final = proyecto / "salida" / "final" / "Edición Ñandú — prueba_tiktok_plan-a_v1.mp4"
    assert final.is_file()
    assert (proyecto / "salida" / "propuestas" / "plan-a.mp4").is_file()
    assert float(sondear(final)["format"]["duration"]) == pytest.approx(7.5, abs=0.1)
    assert not any((proyecto / "trabajo" / "temporal").iterdir())
