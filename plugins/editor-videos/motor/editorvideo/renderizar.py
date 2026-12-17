"""Composición y render final (HU8; research R7, R8 y R9).

`componer` arma las entradas y el `-filter_complex` de un plan; la usan el render final y la
previsualización (HU7). Solo `ffmpeg.py` ejecuta FFmpeg (principio I).
"""

import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from editorvideo import ffmpeg
from editorvideo.configuracion import loudness_objetivo, raiz_plugin
from editorvideo.errores import ErrorEsperable, formatear_segundos
from editorvideo.esquemas.perfiles import PerfilExportacion
from editorvideo.esquemas.plan import PlanEdicion
from editorvideo.perfiles import _par, filtro_encuadre, modo_efectivo, resolver_perfil
from editorvideo.proyecto import Proyecto
from editorvideo.subtitulos import escribir_ass, eventos
from editorvideo.validar import datos_clip, validar_seleccion

LADO_LARGO_PREVISUALIZACION = 540
PICO_MAXIMO_DB = -1.5
RANGO_LRA = 11
# Por debajo de esto el audio es silencio: no hay nada que normalizar.
SILENCIO_LUFS = -70.0

# El `ffmpeg` básico de Homebrew (macOS) no trae libass. Opción A: detenerse y ofrecer las
# dos salidas; quien decide seguir sin subtítulos es el cliente, no el motor.
SIN_FILTRO_SUBTITULOS = (
    "tu FFmpeg no puede incrustar subtítulos (le falta el filtro «subtitles», que viene con libass)\n"
    "para seguir, elige una de estas dos opciones:\n"
    "1) instala la versión completa de FFmpeg (la verificación del entorno indica el comando) y repite;\n"
    "2) pide el video sin subtítulos (una nueva versión del plan con los subtítulos desactivados)"
)


@dataclass
class Composicion:
    entradas: list
    filtro: str  # deja el video en [v] y el audio, aún sin normalizar, en [acat]
    ancho: int
    alto: int
    clips_sin_transcripcion: list[str] = field(default_factory=list)
    subtitulos_incrustados: bool = False


def dimensiones(perfil: PerfilExportacion, calidad: str) -> tuple[int, int]:
    """Final: las del perfil. Previsualización: el lado largo a 540 px y ambos lados pares."""
    if calidad == "final":
        return perfil.ancho, perfil.alto
    factor = LADO_LARGO_PREVISUALIZACION / max(perfil.ancho, perfil.alto)
    return _par(perfil.ancho * factor), _par(perfil.alto * factor)


def componer(
    proyecto: Proyecto,
    plan: PlanEdicion,
    perfil: PerfilExportacion,
    modo: str,
    calidad: str,
    carpeta: Path,
    solo_audio: bool = False,
) -> Composicion:
    """Un solo grafo: por tramo, recorte → encuadre → tiempos desde 0; luego concat y subtítulos.

    `carpeta` es un temporal dentro de `trabajo/temporal/`: ahí van el `.ass` y la fuente, y
    FFmpeg debe ejecutarse con ese `cwd` para usar rutas relativas en el filtro `subtitles`.
    """
    ancho, alto = dimensiones(perfil, calidad)
    entradas: list = []
    cadenas: list[str] = []
    etiquetas: list[str] = []
    datos: dict[str, dict] = {}

    for indice, tramo in enumerate(plan.clips):
        if tramo.archivo not in datos:
            datos[tramo.archivo] = datos_clip(proyecto, tramo.archivo)
        clip = datos[tramo.archivo]
        duracion = tramo.hasta - tramo.desde
        # -ss antes de -i: salta rápido y, al recodificar, con precisión de fotograma.
        entradas += ["-ss", f"{tramo.desde:.3f}", "-t", f"{duracion:.3f}", "-i", proyecto.originales / tramo.archivo]

        if not solo_audio:
            cadenas.append(f"[{indice}:v:0]trim=duration={duracion:.3f},setpts=PTS-STARTPTS[t{indice}]")
            modo_tramo = modo_efectivo(modo, clip["ancho"], clip["alto"], perfil)
            cadenas.append(filtro_encuadre(f"t{indice}", f"v{indice}", modo_tramo, ancho, alto, perfil.fps))
            etiquetas.append(f"[v{indice}]")

        formato = f"aformat=sample_fmts=fltp:sample_rates={perfil.audio_hz}:channel_layouts=stereo"
        if clip["tiene_audio"]:
            cadenas.append(
                f"[{indice}:a:0]aresample={perfil.audio_hz},{formato},apad,"
                f"atrim=duration={duracion:.3f},asetpts=PTS-STARTPTS[a{indice}]"
            )
        else:
            # Clip sin audio: silencio de la misma duración para que concat no se desfase.
            cadenas.append(
                f"anullsrc=r={perfil.audio_hz}:cl=stereo,atrim=duration={duracion:.3f},"
                f"{formato},asetpts=PTS-STARTPTS[a{indice}]"
            )
        etiquetas.append(f"[a{indice}]")

    total = len(plan.clips)
    if solo_audio:
        cadenas.append(f"{''.join(etiquetas)}concat=n={total}:v=0:a=1[acat]")
        return Composicion(entradas, ";".join(cadenas), ancho, alto)

    cadenas.append(f"{''.join(etiquetas)}concat=n={total}:v=1:a=1[vcat][acat]")
    composicion = Composicion(entradas, "", ancho, alto)

    if plan.subtitulos.activado:
        analisis = {archivo: proyecto.analisis_vigente(archivo) for archivo in datos}
        composicion.clips_sin_transcripcion = [
            archivo
            for archivo, clip in datos.items()
            if clip["tiene_audio"] and (analisis[archivo] is None or analisis[archivo].transcripcion is None)
        ]
        frases = eventos(plan, analisis)
        if frases:
            if not ffmpeg.tiene_filtro("subtitles"):
                raise ErrorEsperable(SIN_FILTRO_SUBTITULOS)
            escribir_ass(carpeta / "subtitulos.ass", frases, ancho, alto)
            shutil.copytree(raiz_plugin() / "config" / "fuentes", carpeta / "fuentes")
            cadenas.append("[vcat]subtitles=filename=subtitulos.ass:fontsdir=fuentes[v]")
            composicion.subtitulos_incrustados = True
    if not composicion.subtitulos_incrustados:
        cadenas.append("[vcat]null[v]")

    composicion.filtro = ";".join(cadenas)
    return composicion


def avisos_transcripcion(composicion: Composicion, que: str) -> list[str]:
    faltan = composicion.clips_sin_transcripcion
    if not faltan:
        return []
    if not composicion.subtitulos_incrustados:
        return [f"no hay transcripción; {que} va sin subtítulos"]
    return [f"no hay transcripción de «{archivo}»; ese tramo va sin subtítulos" for archivo in faltan]


def leer_loudnorm(stderr: str) -> dict:
    """El último bloque JSON que imprime `loudnorm=print_format=json`."""
    bloques = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr)
    if not bloques:
        raise ErrorEsperable("no se pudo medir el volumen del audio", detalle=stderr[-4000:])
    return json.loads(bloques[-1])


def _numero(valor) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return float("-inf")


def medir_volumen(proyecto, plan, perfil, modo, carpeta, objetivo: float) -> dict:
    """Pasada 1 de loudnorm sobre el audio ya compuesto, sin video (research R9)."""
    composicion = componer(proyecto, plan, perfil, modo, "final", carpeta, solo_audio=True)
    filtro = (
        f"{composicion.filtro};[acat]loudnorm=I={objetivo}:TP={PICO_MAXIMO_DB}:LRA={RANGO_LRA}"
        ":print_format=json[a]"
    )
    stderr = ffmpeg.ejecutar([*composicion.entradas, "-filter_complex", filtro, "-map", "[a]", "-f", "null", "-"], cwd=carpeta)
    return leer_loudnorm(stderr)


def formatear_lufs(valor: float | None) -> str:
    if valor is None:
        return "sin audio"
    signo = "−" if valor < 0 else ""
    return f"{signo}{abs(valor):.1f}".replace(".", ",") + " LUFS"


def nombre_final(proyecto: Proyecto, perfil: str, plan: PlanEdicion) -> str:
    """`<proyecto>_<perfil>_plan-<id>_v<version>.mp4` (FR-023; data-model.md §7)."""
    return f"{proyecto.nombre}_{perfil}_plan-{plan.id}_v{plan.version}.mp4"


def renderizar(proyecto: Proyecto, sobrescribir: bool = False) -> tuple[Path, dict, list[str]]:
    seleccion, _, plan, avisos = validar_seleccion(proyecto)
    perfil = resolver_perfil(seleccion.perfil, seleccion.ancho, seleccion.alto)
    destino = proyecto.final / nombre_final(proyecto, seleccion.perfil, plan)
    if destino.exists() and not sobrescribir:
        raise ErrorEsperable(f"ya existe «{destino.name}»; usa --sobrescribir para reemplazarlo")
    objetivo = loudness_objetivo(proyecto.espacio)

    proyecto.temporal.mkdir(parents=True, exist_ok=True)
    carpeta = Path(tempfile.mkdtemp(prefix="render-", dir=proyecto.temporal))
    try:
        try:
            medida = medir_volumen(proyecto, plan, perfil, seleccion.modo_encuadre, carpeta, objetivo)
            composicion = componer(proyecto, plan, perfil, seleccion.modo_encuadre, "final", carpeta)
            avisos += avisos_transcripcion(composicion, "el video")

            if _numero(medida["input_i"]) > SILENCIO_LUFS:
                volumen = (
                    f"loudnorm=I={objetivo}:TP={PICO_MAXIMO_DB}:LRA={RANGO_LRA}"
                    f":measured_I={medida['input_i']}:measured_TP={medida['input_tp']}"
                    f":measured_LRA={medida['input_lra']}:measured_thresh={medida['input_thresh']}"
                    f":offset={medida['target_offset']}:linear=true:print_format=json,"
                    f"aresample={perfil.audio_hz}"
                )
            else:
                volumen = "anull"
            parcial = carpeta / "final.mp4"
            stderr = ffmpeg.ejecutar(
                [
                    *composicion.entradas,
                    "-filter_complex", f"{composicion.filtro};[acat]{volumen}[a]",
                    "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                    "-pix_fmt", perfil.pix_fmt, "-r", str(perfil.fps),
                    "-c:a", "aac", "-b:a", f"{perfil.audio_kbps}k", "-ar", str(perfil.audio_hz), "-ac", "2",
                    *(["-movflags", "+faststart"] if perfil.faststart else []),
                    "-y", parcial,
                ],
                cwd=carpeta,
            )
        except ErrorEsperable as error:
            if error.detalle is None:
                raise
            raise ErrorEsperable(
                "no se pudo crear el video final (detalle en trabajo/registro.txt)", detalle=error.detalle
            ) from None

        lufs = _numero(leer_loudnorm(stderr)["output_i"]) if volumen != "anull" else None
        proyecto.final.mkdir(parents=True, exist_ok=True)
        os.replace(parcial, destino)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)

    datos = ffmpeg.sondear(destino)
    datos["lufs"] = lufs
    return destino, datos, avisos


def resumen(destino: Path, proyecto: Proyecto, datos: dict) -> str:
    relativa = destino.relative_to(proyecto.raiz).as_posix()
    return (
        f"{relativa} ({datos['ancho']}x{datos['alto']}, {formatear_segundos(round(datos['duracion_s'], 1))}"
        f", {formatear_lufs(datos.get('lufs'))})"
    )
