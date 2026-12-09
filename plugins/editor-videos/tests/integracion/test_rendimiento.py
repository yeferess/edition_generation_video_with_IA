"""Rendimiento en el equipo de referencia (FR-020, FR-031, SC-006, SC-008).

Solo se ejecuta con `EDITORVIDEO_EQUIPO_REFERENCIA=1` y `-m lento`, en un portátil de 4
núcleos, 8 GB de RAM y sin tarjeta gráfica dedicada:

    EDITORVIDEO_EQUIPO_REFERENCIA=1 pytest plugins/editor-videos/tests -m lento -s
"""

import json
import os
import platform
import subprocess
import time

import pytest

pytestmark = [pytest.mark.lento, pytest.mark.requiere_ffmpeg]

DURACION_PLAN_S = 60.0
LIMITE_FINAL_S = 120.0  # ≤ 2 min por minuto de video


def _ram_gb() -> float | None:
    try:
        if os.name == "nt":
            import ctypes

            class Estado(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            estado = Estado()
            estado.dwLength = ctypes.sizeof(Estado)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado))
            return estado.ullTotalPhys / 1024**3
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3
    except (AttributeError, OSError, ValueError):
        return None


def _version_ffmpeg() -> str:
    salida = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, errors="replace").stdout
    return salida.splitlines()[0] if salida else "desconocida"


@pytest.mark.skipif(
    os.environ.get("EDITORVIDEO_EQUIPO_REFERENCIA") != "1",
    reason="solo en el equipo de referencia (EDITORVIDEO_EQUIPO_REFERENCIA=1)",
)
def test_render_de_un_minuto(tmp_path, ejecutar_cli):
    proyecto = tmp_path / "Rendimiento Ñandú"
    assert ejecutar_cli("generar-prueba", proyecto).returncode == 0
    assert ejecutar_cli("analizar", proyecto, "--transcriptor", "simulado").returncode == 0

    # Plan de 60 s: los tres clips completos (15 s) repetidos cuatro veces.
    bloque = [
        {"archivo": "escena.mp4", "desde": 0.0, "hasta": 7.0},
        {"archivo": "vertical.mp4", "desde": 0.0, "hasta": 5.0},
        {"archivo": "mudo.mp4", "desde": 0.0, "hasta": 3.0},
    ]
    plan = {"version_esquema": 1, "id": "m", "version": 1, "titulo": "Un minuto",
            "clips": bloque * 4, "subtitulos": {"activado": True, "modo": "frase"}}
    (proyecto / "trabajo" / "planes" / "plan-m.v1.json").write_text(json.dumps(plan), encoding="utf-8")
    assert ejecutar_cli("seleccionar", proyecto, "plan-m.v1.json", "--perfil", "instagram_reel").returncode == 0

    inicio = time.perf_counter()
    final = ejecutar_cli("renderizar", proyecto)
    tiempo_final = time.perf_counter() - inicio
    inicio = time.perf_counter()
    vista = ejecutar_cli("previsualizar", proyecto, "plan-m.v1.json")
    tiempo_vista = time.perf_counter() - inicio

    ram = _ram_gb()
    print(
        f"\nEquipo: {os.cpu_count()} núcleos, "
        f"{f'{ram:.1f} GB de RAM' if ram else 'RAM desconocida'}, "
        f"{platform.system()} {platform.release()}, {_version_ffmpeg()}"
        f"\nRender final de {DURACION_PLAN_S:.0f} s: {tiempo_final:.1f} s (límite {LIMITE_FINAL_S:.0f} s)"
        f"\nPrevisualización: {tiempo_vista:.1f} s (límite {tiempo_final / 3:.1f} s, 1/3 del final)"
    )
    assert final.returncode == 0, final.stderr
    assert vista.returncode == 0, vista.stderr
    assert tiempo_final <= LIMITE_FINAL_S
    assert tiempo_vista <= tiempo_final / 3
