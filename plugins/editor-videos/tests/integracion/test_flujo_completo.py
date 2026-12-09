"""Extremo a extremo en una sola prueba (RNF-004; SC-001; quickstart.md §2).

generar-prueba → analizar (simulado) → validar → previsualizar → seleccionar → renderizar.
"""

import re
import subprocess

import pytest

pytestmark = pytest.mark.requiere_ffmpeg


def test_flujo_completo(tmp_path, ejecutar_cli, sondear):
    proyecto = tmp_path / "Mis Videos" / "proyectos" / "Proyecto Ñandú"

    def paso(*args):
        resultado = ejecutar_cli(*args)
        assert resultado.returncode == 0, f"{args[0]}: {resultado.stderr}"
        assert "Traceback" not in resultado.stdout + resultado.stderr
        return resultado.stdout

    # 1. Material de prueba
    paso("generar-prueba", proyecto)

    # 2. Análisis con el transcriptor simulado
    salida = paso("analizar", proyecto, "--transcriptor", "simulado")
    assert len(list((proyecto / "trabajo" / "analisis").glob("*.json"))) == 3
    assert "Analizado: escena.mp4 (7,00 s, 2 escenas)" in salida

    # 3. Validación
    salida = paso("validar", proyecto, "plan-a.v1.json", "--perfil", "instagram_reel")
    assert "Plan válido: plan-a.v1.json (3 clips, 10,0 s)" in salida
    assert salida.count("Aviso: ") == 2  # escena.mp4 y mudo.mp4 son horizontales

    # 4. Previsualización
    salida = paso("previsualizar", proyecto, "plan-a.v1.json")
    assert "Previsualización: salida/propuestas/plan-a.mp4 (10,0 s, 304x540)" in salida
    datos = sondear(proyecto / "salida" / "propuestas" / "plan-a.mp4")
    video = next(f for f in datos["streams"] if f["codec_type"] == "video")
    assert (video["width"], video["height"]) == (304, 540)

    # 5. Selección: el requisito del render (FR-028)
    paso("seleccionar", proyecto, "plan-a.v1.json", "--perfil", "instagram_reel", "--modo-encuadre", "recortar")

    # 6. Render final
    salida = paso("renderizar", proyecto)
    final = proyecto / "salida" / "final" / "Proyecto Ñandú_instagram_reel_plan-a_v1.mp4"
    assert final.is_file()
    assert "Video final: salida/final/Proyecto Ñandú_instagram_reel_plan-a_v1.mp4 (1080x1920, 10,0 s, " in salida
    datos = sondear(final)
    video = next(f for f in datos["streams"] if f["codec_type"] == "video")
    audio = next(f for f in datos["streams"] if f["codec_type"] == "audio")
    assert (video["width"], video["height"], video["codec_name"], video["pix_fmt"]) == (1080, 1920, "h264", "yuv420p")
    assert audio["codec_name"] == "aac"
    assert float(datos["format"]["duration"]) == pytest.approx(10.0, abs=0.1)
    medida = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(final), "-filter_complex", "ebur128", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    ).stderr
    assert float(re.findall(r"I:\s+(-?[\d.]+) LUFS", medida)[-1]) == pytest.approx(-14.0, abs=1.0)
