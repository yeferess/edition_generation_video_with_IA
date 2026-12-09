"""Subtítulos `.ass` por frase, en la línea de tiempo del plan (research R6; FR-026).

Estilo predeterminado (clarificación del 2026-12-07): letra sin serifa en negrita, blanca con
borde negro, centrada, con el texto a ~70 % de la altura y tamaño ~5 % de la altura.
"""

from pathlib import Path

from editorvideo.esquemas.analisis import AnalisisClip
from editorvideo.esquemas.plan import PlanEdicion

FUENTE = "Roboto"  # config/fuentes/Roboto-Bold.ttf
DURACION_MINIMA_S = 0.05


def _tiempo(segundos: float) -> str:
    centesimas = int(round(segundos * 100))
    horas, resto = divmod(centesimas, 360000)
    minutos, resto = divmod(resto, 6000)
    segs, cent = divmod(resto, 100)
    return f"{horas}:{minutos:02d}:{segs:02d}.{cent:02d}"


def _texto(texto: str) -> str:
    """Escapa lo que libass interpretaría como etiquetas o saltos."""
    limpio = " ".join(texto.split())
    return limpio.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def eventos(plan: PlanEdicion, analisis: dict[str, AnalisisClip | None]) -> list[tuple[float, float, str]]:
    """Frases trasladadas del clip al video; lo que queda fuera de cada tramo se recorta."""
    resultado = []
    inicio_tramo = 0.0
    for tramo in plan.clips:
        datos = analisis.get(tramo.archivo)
        if datos is not None and datos.transcripcion is not None:
            for segmento in datos.transcripcion.segmentos:
                desde = max(segmento.inicio, tramo.desde)
                hasta = min(segmento.fin, tramo.hasta)
                if hasta - desde >= DURACION_MINIMA_S:
                    resultado.append(
                        (inicio_tramo + desde - tramo.desde, inicio_tramo + hasta - tramo.desde, segmento.texto)
                    )
        inicio_tramo += tramo.hasta - tramo.desde
    return resultado


def escribir_ass(destino: Path, frases: list[tuple[float, float, str]], ancho: int, alto: int) -> None:
    tamano = max(8, round(alto * 0.05))
    margen_superior = round(alto * 0.70)  # alineación 8: el texto empieza a ~70 % de la altura
    margen_lateral = round(ancho * 0.05)
    lineas = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {ancho}",
        f"PlayResY: {alto}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Predeterminado,{FUENTE},{tamano},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,1,3,0,8,{margen_lateral},{margen_lateral},{margen_superior},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for inicio, fin, texto in frases:
        lineas.append(f"Dialogue: 0,{_tiempo(inicio)},{_tiempo(fin)},Predeterminado,,0,0,0,,{_texto(texto)}")
    with open(destino, "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write("\n".join(lineas) + "\n")
