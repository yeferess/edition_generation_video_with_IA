"""Render final (contracts/renderizar.md; HU8; FR-021 a FR-030)."""

import hashlib
import json
import re
import shutil
import struct
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from editorvideo import ffmpeg as modulo_ffmpeg
from editorvideo.errores import ErrorEsperable
from editorvideo.esquemas.analisis import AnalisisClip
from editorvideo.proyecto import Proyecto
from editorvideo.renderizar import renderizar

pytestmark = pytest.mark.requiere_ffmpeg

# Segmentos fijos (tiempos del clip). Línea de tiempo del plan: escena 1–6 s → 0–5 s,
# vertical 0–3 s → 5–8 s y mudo 0–2 s → 8–10 s.
SEGMENTOS = {
    "escena.mp4": [(1.5, 3.5, "Hola, esta es la escena principal."), (4.5, 6.5, "Ahora cambia la imagen.")],
    "vertical.mp4": [(0.5, 2.5, "Esta es la toma vertical.")],
    "mudo.mp4": [],
}
INSTANTE_SUBTITULO = 1.5  # dentro de la primera frase (0,5–2,5 s en el video)


def escribir_analisis(raiz: Path, con_transcripcion: bool = True) -> None:
    """Análisis vigentes sin depender de US5: huella y duración de los archivos reales."""
    proyecto = Proyecto(raiz)
    proyecto.analisis.mkdir(parents=True, exist_ok=True)
    for archivo, segmentos in SEGMENTOS.items():
        ruta = proyecto.originales / archivo
        datos = modulo_ffmpeg.sondear(ruta)
        estado = ruta.stat()
        transcripcion = {
            "proveedor": "simulado",
            "idioma": "es",
            "segmentos": [{"inicio": i, "fin": f, "texto": t} for i, f, t in segmentos],
        }
        analisis = AnalisisClip.model_validate(
            {
                "version_esquema": 1,
                "archivo": archivo,
                **datos,
                "transcripcion": transcripcion if con_transcripcion else None,
                "escenas": [{"inicio": 0.0, "fin": datos["duracion_s"]}],
                "aviso": None if con_transcripcion else "no hay transcriptor disponible",
                "huella": {"tamano_bytes": estado.st_size, "modificado_ns": estado.st_mtime_ns},
                "generado_en": datetime.now(timezone.utc).isoformat(),
            }
        )
        proyecto.ruta_analisis(archivo).write_text(analisis.model_dump_json(indent=2), encoding="utf-8")


def seleccionar(ejecutar_cli, proyecto, plan="plan-a.v1.json", *extra):
    resultado = ejecutar_cli("seleccionar", proyecto, plan, *extra)
    assert resultado.returncode == 0, resultado.stderr


def escribir_plan(proyecto: Path, nombre: str, clips: list, subtitulos: bool = True) -> None:
    plan_id = re.match(r"plan-([a-z0-9]+)\.v1\.json", nombre).group(1)
    datos = {
        "version_esquema": 1, "id": plan_id, "version": 1, "basado_en": None, "titulo": "Variante",
        "clips": [{"archivo": a, "desde": d, "hasta": h} for a, d, h in clips],
        "subtitulos": {"activado": subtitulos, "modo": "frase"},
    }
    (proyecto / "trabajo" / "planes" / nombre).write_text(json.dumps(datos), encoding="utf-8")


def final(proyecto: Path, perfil: str, plan: str = "a") -> Path:
    return proyecto / "salida" / "final" / f"{proyecto.name}_{perfil}_plan-{plan}_v1.mp4"


def flujos(datos, tipo):
    return [f for f in datos["streams"] if f["codec_type"] == tipo]


def atomos(ruta: Path) -> list[str]:
    """Átomos de primer nivel del MP4, en orden."""
    nombres = []
    with open(ruta, "rb") as archivo:
        while cabecera := archivo.read(8):
            tamano, tipo = struct.unpack(">I4s", cabecera)
            nombres.append(tipo.decode("latin-1"))
            if tamano == 1:
                tamano = struct.unpack(">Q", archivo.read(8))[0]
                archivo.seek(tamano - 16, 1)
            elif tamano == 0:
                break
            else:
                archivo.seek(tamano - 8, 1)
    return nombres


def loudness(ruta: Path) -> float:
    salida = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(ruta), "-filter_complex", "ebur128", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    ).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", salida)[-1])


def fotograma(ruta: Path, instante: float, recorte: str) -> tuple[bytes, int]:
    """Píxeles en gris de un recorte («crop=ancho:alto:x:y») del fotograma, y su ancho."""
    sonda = subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-ss", str(instante), "-i", str(ruta), "-frames:v", "1",
         "-vf", f"{recorte},format=gray", "-f", "rawvideo", "-"],
        capture_output=True, check=True,
    )
    return sonda.stdout, int(re.match(r"crop=(\d+):", recorte).group(1))


def detalle(pixeles: bytes, ancho: int) -> float:
    """Diferencia media entre píxeles vecinos: baja en una zona desenfocada."""
    total, cuenta = 0, 0
    for fila in range(0, len(pixeles) // ancho):
        inicio = fila * ancho
        linea = pixeles[inicio : inicio + ancho]
        total += sum(abs(a - b) for a, b in zip(linea, linea[1:]))
        cuenta += ancho - 1
    return total / cuenta


@pytest.fixture(scope="module")
def base(proyecto_prueba, tmp_path_factory) -> Path:
    destino = tmp_path_factory.mktemp("render") / "Mis Videos" / "proyectos" / "Proyecto Ñandú"
    shutil.copytree(proyecto_prueba, destino)
    escribir_analisis(destino)
    return destino


@pytest.fixture
def proyecto(base, tmp_path) -> Path:
    destino = tmp_path / "Espacio Ñandú" / "proyectos" / "Proyecto Ñandú"
    shutil.copytree(base, destino)
    return destino


PERFILES = [
    ("instagram_reel", [], 1080, 1920),
    ("instagram_carrusel", [], 1080, 1350),
    ("tiktok", [], 1080, 1920),
    ("personalizado", ["--ancho", "1280", "--alto", "720"], 1280, 720),
]


@pytest.mark.parametrize("perfil, extra, ancho, alto", PERFILES, ids=[p[0] for p in PERFILES])
def test_formato_por_perfil(proyecto, ejecutar_cli, sondear, perfil, extra, ancho, alto):
    seleccionar(ejecutar_cli, proyecto, "plan-a.v1.json", "--perfil", perfil, *extra)

    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 0, resultado.stderr
    ruta = final(proyecto, perfil)
    assert ruta.is_file()
    assert f"Video final: salida/final/{ruta.name} ({ancho}x{alto}, " in resultado.stdout
    datos = sondear(ruta)
    video, audio = flujos(datos, "video"), flujos(datos, "audio")
    assert (video[0]["width"], video[0]["height"]) == (ancho, alto)
    assert video[0]["codec_name"] == "h264"
    assert video[0]["pix_fmt"] == "yuv420p"
    assert audio[0]["codec_name"] == "aac"
    assert float(datos["format"]["duration"]) == pytest.approx(10.0, abs=0.1)
    nombres = atomos(ruta)
    assert nombres.index("moov") < nombres.index("mdat")
    assert loudness(ruta) == pytest.approx(-14.0, abs=1.0)
    assert not any((proyecto / "trabajo" / "temporal").iterdir())


def test_nombre_y_avisos(proyecto, ejecutar_cli):
    seleccionar(ejecutar_cli, proyecto, "plan-a.v1.json", "--perfil", "instagram_reel")

    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 0, resultado.stderr
    assert (proyecto / "salida" / "final" / "Proyecto Ñandú_instagram_reel_plan-a_v1.mp4").is_file()
    assert "Aviso: el clip «escena.mp4» es horizontal y el perfil vertical; se ajustará rellenando" in resultado.stdout
    assert re.search(r"\(1080x1920, 10,0 s, −1[345],\d LUFS\)", resultado.stdout), resultado.stdout


def test_loudness_de_la_empresa(proyecto, ejecutar_cli):
    espacio = proyecto.parents[1]
    (espacio / "config").mkdir()
    (espacio / "config" / "empresa.yaml").write_text("loudness_objetivo_lufs: -18\n", encoding="utf-8")
    seleccionar(ejecutar_cli, proyecto, "plan-a.v1.json", "--perfil", "tiktok")

    assert ejecutar_cli("renderizar", proyecto).returncode == 0

    assert loudness(final(proyecto, "tiktok")) == pytest.approx(-18.0, abs=1.0)


def test_recortar_vertical_llena_el_cuadro(proyecto, ejecutar_cli):
    escribir_plan(proyecto, "plan-v.v1.json", [("vertical.mp4", 0.0, 5.0)], subtitulos=False)
    seleccionar(ejecutar_cli, proyecto, "plan-v.v1.json", "--perfil", "instagram_reel", "--modo-encuadre", "recortar")

    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 0, resultado.stderr
    assert "Aviso:" not in resultado.stdout
    ruta = final(proyecto, "instagram_reel", "v")
    for filtro in ("crop=1080:40:0:0", "crop=1080:40:0:1880", "crop=40:1920:0:0", "crop=40:1920:1040:0"):
        pixeles, _ = fotograma(ruta, 2.0, filtro)
        assert sum(pixeles) / len(pixeles) > 16, filtro  # no es una franja negra


def test_rellenar_horizontal_con_fondo_desenfocado(proyecto, ejecutar_cli):
    escribir_plan(proyecto, "plan-h.v1.json", [("escena.mp4", 0.0, 3.0)], subtitulos=False)
    seleccionar(ejecutar_cli, proyecto, "plan-h.v1.json", "--perfil", "instagram_reel", "--modo-encuadre", "recortar")

    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 0, resultado.stderr
    # Horizontal en un perfil vertical: se rellena aunque se pidió recortar, y se avisa.
    assert "Aviso: el clip «escena.mp4» es horizontal y el perfil vertical" in resultado.stdout
    ruta = final(proyecto, "instagram_reel", "h")
    arriba, ancho = fotograma(ruta, 1.0, "crop=1080:300:0:100")
    centro, _ = fotograma(ruta, 1.0, "crop=1080:300:0:810")
    assert sum(arriba) / len(arriba) > 16  # hay fondo, no negro
    assert detalle(arriba, ancho) < detalle(centro, ancho) / 3


def test_subtitulos_incrustados_a_70_por_ciento(proyecto, ejecutar_cli):
    escribir_plan(proyecto, "plan-s.v1.json", [("escena.mp4", 1.0, 6.0)], subtitulos=True)
    escribir_plan(proyecto, "plan-n.v1.json", [("escena.mp4", 1.0, 6.0)], subtitulos=False)
    for plan in ("plan-s.v1.json", "plan-n.v1.json"):
        seleccionar(ejecutar_cli, proyecto, plan, "--perfil", "personalizado", "--ancho", "1280", "--alto", "720")
        assert ejecutar_cli("renderizar", proyecto).returncode == 0

    con, ancho = fotograma(final(proyecto, "personalizado", "s"), INSTANTE_SUBTITULO, "crop=1280:72:0:504")
    sin, _ = fotograma(final(proyecto, "personalizado", "n"), INSTANTE_SUBTITULO, "crop=1280:72:0:504")
    arriba_con, _ = fotograma(final(proyecto, "personalizado", "s"), INSTANTE_SUBTITULO, "crop=1280:72:0:100")
    arriba_sin, _ = fotograma(final(proyecto, "personalizado", "n"), INSTANTE_SUBTITULO, "crop=1280:72:0:100")

    diferencia = sum(abs(a - b) for a, b in zip(con, sin)) / len(con)
    diferencia_arriba = sum(abs(a - b) for a, b in zip(arriba_con, arriba_sin)) / len(arriba_con)
    assert diferencia > 5  # el texto está en la franja del ~70 % de la altura
    assert diferencia > 4 * diferencia_arriba  # y no en otra parte


def test_sin_seleccion(proyecto, ejecutar_cli):
    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 1
    assert "Error: no hay selección guardada; primero elige un plan y un perfil (seleccionar)" in resultado.stderr
    assert not any((proyecto / "salida" / "final").iterdir())


def test_no_sobrescribe_sin_permiso(proyecto, ejecutar_cli):
    escribir_plan(proyecto, "plan-c.v1.json", [("vertical.mp4", 0.0, 1.0)], subtitulos=False)
    seleccionar(ejecutar_cli, proyecto, "plan-c.v1.json", "--perfil", "tiktok")
    ruta = final(proyecto, "tiktok", "c")
    ruta.write_bytes(b"entrega anterior")

    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 1
    assert f"Error: ya existe «{ruta.name}»; usa --sobrescribir para reemplazarlo" in resultado.stderr
    assert ruta.read_bytes() == b"entrega anterior"

    resultado = ejecutar_cli("renderizar", proyecto, "--sobrescribir")

    assert resultado.returncode == 0, resultado.stderr
    assert ruta.read_bytes() != b"entrega anterior"


def test_sin_transcripcion_va_sin_subtitulos(proyecto, ejecutar_cli):
    escribir_analisis(proyecto, con_transcripcion=False)
    seleccionar(ejecutar_cli, proyecto, "plan-a.v1.json", "--perfil", "tiktok")

    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 0, resultado.stderr
    assert "Aviso: no hay transcripción; el video va sin subtítulos" in resultado.stdout
    assert final(proyecto, "tiktok").is_file()


def test_seleccion_invalida(proyecto, ejecutar_cli):
    seleccionar(ejecutar_cli, proyecto, "plan-a.v1.json", "--perfil", "tiktok")
    (proyecto / "entrada" / "originales" / "vertical.mp4").unlink()

    resultado = ejecutar_cli("renderizar", proyecto)

    assert resultado.returncode == 1
    assert "no existe el clip «vertical.mp4»" in resultado.stderr


def test_si_ffmpeg_falla_no_queda_final_a_medias(proyecto, ejecutar_cli, monkeypatch):
    seleccionar(ejecutar_cli, proyecto, "plan-a.v1.json", "--perfil", "tiktok")
    original = modulo_ffmpeg.ejecutar

    def falla_al_codificar(argumentos, cwd=None):
        texto = [str(a) for a in argumentos]
        if texto[-1].endswith(".mp4"):
            Path(cwd or ".", texto[-1]).write_bytes(b"a medias")
            raise ErrorEsperable("FFmpeg no pudo completar la operación", detalle="fallo simulado")
        return original(argumentos, cwd=cwd)

    monkeypatch.setattr(modulo_ffmpeg, "ejecutar", falla_al_codificar)

    with pytest.raises(ErrorEsperable) as error:
        renderizar(Proyecto(proyecto))

    assert "no se pudo crear el video final" in error.value.mensaje
    assert not any((proyecto / "salida" / "final").iterdir())
    assert not any((proyecto / "trabajo" / "temporal").iterdir())


def test_ayuda(ejecutar_cli):
    resultado = ejecutar_cli("renderizar", "--help")

    assert resultado.returncode == 0
    assert resultado.stdout.startswith("uso: editorvideo renderizar")
    assert "--sobrescribir" in resultado.stdout
    assert "usage:" not in resultado.stdout


def test_hash_de_entrada_intacto(proyecto, ejecutar_cli):
    antes = {r: hashlib.sha256(r.read_bytes()).hexdigest() for r in (proyecto / "entrada").rglob("*") if r.is_file()}
    seleccionar(ejecutar_cli, proyecto, "plan-a.v1.json", "--perfil", "tiktok")

    assert ejecutar_cli("renderizar", proyecto).returncode == 0

    despues = {r: hashlib.sha256(r.read_bytes()).hexdigest() for r in (proyecto / "entrada").rglob("*") if r.is_file()}
    assert despues == antes
