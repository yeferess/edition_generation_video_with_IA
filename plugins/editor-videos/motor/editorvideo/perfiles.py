"""Perfiles de exportación: resolución, orientación y encuadre (research R7; data-model.md §3–§4)."""

from editorvideo.configuracion import cargar_perfiles
from editorvideo.errores import ErrorEsperable
from editorvideo.esquemas.perfiles import PerfilExportacion
from editorvideo.esquemas.seleccion import PERFIL_PERSONALIZADO, comprobar_dimension

PERFIL_PREDETERMINADO = "instagram_reel"
MODO_PREDETERMINADO = "rellenar"


def orientacion(ancho: int, alto: int) -> str:
    if alto > ancho:
        return "vertical"
    if ancho > alto:
        return "horizontal"
    return "cuadrado"


def errores_perfil(perfil: str, ancho: int | None, alto: int | None) -> list[str]:
    """Las reglas de `Seleccion.perfil`, `Seleccion.ancho` y `Seleccion.alto`, una línea por error."""
    perfiles = cargar_perfiles()
    if perfil not in perfiles:
        return [f"perfil: «{perfil}» no existe; perfiles disponibles: {', '.join(perfiles)}"]
    errores = []
    for nombre, valor in (("ancho", ancho), ("alto", alto)):
        try:
            comprobar_dimension(nombre, valor, perfil)
        except ValueError as error:
            errores.append(f"{nombre}: {error}")
    return errores


def resolver_perfil(perfil: str, ancho: int | None = None, alto: int | None = None) -> PerfilExportacion:
    """Devuelve el perfil con dimensiones concretas, o un ErrorEsperable con todas las líneas."""
    errores = errores_perfil(perfil, ancho, alto)
    if errores:
        raise ErrorEsperable("\n".join(errores))
    base = cargar_perfiles()[perfil]
    if perfil == PERFIL_PERSONALIZADO:
        return base.model_copy(update={"ancho": ancho, "alto": alto})
    return base


def modo_efectivo(modo: str, ancho_clip: int, alto_clip: int, perfil: PerfilExportacion) -> str:
    """Si la orientación del clip no coincide con la del perfil, siempre se rellena (clarificación 1)."""
    if orientacion(ancho_clip, alto_clip) != orientacion(perfil.ancho, perfil.alto):
        return "rellenar"
    return modo


def _par(valor: float) -> int:
    return max(2, int(round(valor / 2)) * 2)


def filtro_encuadre(entrada: str, salida: str, modo: str, ancho: int, alto: int, fps: int) -> str:
    """Cadena de filtros que lleva un tramo al cuadro `ancho`x`alto` (research R7).

    - recortar: cubre el cuadro y recorta al centro.
    - rellenar: el clip completo, centrado, sobre él mismo reducido a 1/4, desenfocado y
      reescalado al cuadro.
    Todos los tramos salen con `setsar=1`, `yuv420p` y los fps del perfil, para poder unirlos.
    """
    comun = f"setsar=1,fps={fps},format=yuv420p"
    if modo == "recortar":
        return (
            f"[{entrada}]scale={ancho}:{alto}:force_original_aspect_ratio=increase,"
            f"crop={ancho}:{alto},{comun}[{salida}]"
        )
    ancho_fondo, alto_fondo = _par(ancho / 4), _par(alto / 4)
    return (
        f"[{entrada}]split=2[{salida}f][{salida}c];"
        f"[{salida}f]scale={ancho_fondo}:{alto_fondo}:force_original_aspect_ratio=increase,"
        f"crop={ancho_fondo}:{alto_fondo},boxblur=luma_radius=10:luma_power=2,"
        f"scale={ancho}:{alto},setsar=1[{salida}fondo];"
        f"[{salida}c]scale={ancho}:{alto}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        f"setsar=1[{salida}frente];"
        f"[{salida}fondo][{salida}frente]overlay=x=(W-w)/2:y=(H-h)/2,{comun}[{salida}]"
    )


def aviso_orientacion(archivo: str, ancho_clip: int, alto_clip: int, perfil: PerfilExportacion) -> str | None:
    del_clip = orientacion(ancho_clip, alto_clip)
    del_perfil = orientacion(perfil.ancho, perfil.alto)
    if del_clip == del_perfil:
        return None
    return (
        f"el clip «{archivo}» es {del_clip} y el perfil {del_perfil}; "
        "se ajustará rellenando el espacio con fondo desenfocado"
    )
