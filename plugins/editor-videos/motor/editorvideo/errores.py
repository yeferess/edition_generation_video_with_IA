"""Errores esperables y traducción de errores de Pydantic al español (research R2)."""

from pydantic import ValidationError


class ErrorEsperable(Exception):
    """Error previsto: la CLI lo muestra como «Error: <mensaje>» y sale con código 1, sin traza.

    `detalle` guarda información técnica (p. ej. la salida de FFmpeg) que va al registro,
    nunca a la pantalla.
    """

    def __init__(self, mensaje: str, detalle: str | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.detalle = detalle


def formatear_numero(valor: float) -> str:
    """3.0 -> «3,0»; 7.25 -> «7,25»."""
    texto = f"{valor:.2f}".rstrip("0")
    if texto.endswith("."):
        texto += "0"
    return texto.replace(".", ",")


def formatear_segundos(valor: float) -> str:
    return f"{formatear_numero(valor)} s"


def _ruta_campo(loc: tuple) -> str:
    texto = ""
    for parte in loc:
        if isinstance(parte, int):
            texto += f"[{parte}]"
        else:
            texto += f".{parte}" if texto else str(parte)
    return texto or "documento"


def _clip_de(loc: tuple, documento) -> str | None:
    if len(loc) >= 2 and loc[0] == "clips" and isinstance(loc[1], int) and isinstance(documento, dict):
        clips = documento.get("clips")
        if isinstance(clips, list) and loc[1] < len(clips) and isinstance(clips[loc[1]], dict):
            archivo = clips[loc[1]].get("archivo")
            if isinstance(archivo, str) and archivo:
                return archivo
    return None


def _limite(valor) -> str:
    """Límite de una regla: 0.0 -> «0»; 0.5 -> «0,5»."""
    if isinstance(valor, (int, float)) and float(valor).is_integer():
        return str(int(valor))
    if isinstance(valor, float):
        return formatear_numero(valor)
    return str(valor)


def _mensaje(error: dict) -> str:
    tipo = error["type"]
    ctx = error.get("ctx") or {}
    campo = error["loc"][-1] if error["loc"] else ""

    if tipo == "value_error":
        return str(ctx.get("error", "valor no válido"))
    if tipo == "missing":
        return "es obligatorio"
    if tipo == "extra_forbidden":
        return f"campo desconocido «{campo}»"
    if tipo == "greater_than":
        return f"debe ser mayor que {_limite(ctx['gt'])}"
    if tipo == "greater_than_equal":
        return f"debe ser mayor o igual que {_limite(ctx['ge'])}"
    if tipo == "less_than":
        return f"debe ser menor que {_limite(ctx['lt'])}"
    if tipo == "less_than_equal":
        return f"debe ser menor o igual que {_limite(ctx['le'])}"
    if tipo == "literal_error":
        return f"debe ser uno de: {ctx.get('expected', '').replace(' or ', ', ')}"
    if tipo == "string_pattern_mismatch":
        return "tiene un formato no válido"
    if tipo == "string_too_short":
        minimo = ctx.get("min_length", 1)
        return "no puede estar vacío" if minimo == 1 else f"debe tener al menos {minimo} caracteres"
    if tipo == "string_too_long":
        return f"debe tener como máximo {ctx.get('max_length')} caracteres"
    if tipo == "too_short":
        return f"debe tener al menos {ctx.get('min_length')} elemento(s)"
    if tipo in ("int_type", "int_parsing", "int_from_float"):
        return "debe ser un número entero"
    if tipo in ("float_type", "float_parsing"):
        return "debe ser un número"
    if tipo in ("bool_type", "bool_parsing"):
        return "debe ser verdadero o falso"
    if tipo == "string_type":
        return "debe ser texto"
    if tipo == "list_type":
        return "debe ser una lista"
    if tipo in ("dict_type", "model_type", "model_attributes_type"):
        return "debe ser un objeto"
    if tipo == "timezone_aware":
        return "debe ser una fecha y hora con zona horaria (ISO 8601)"
    if tipo.startswith("datetime"):
        return "debe ser una fecha y hora ISO 8601"
    return "valor no válido"


def traducir_errores_pydantic(error: ValidationError, documento=None) -> list[str]:
    """Una línea en español por error: «clips[0].hasta (clip «x.mp4»): mensaje»."""
    lineas = []
    for detalle in error.errors(include_url=False):
        loc = tuple(detalle["loc"])
        ruta = _ruta_campo(loc)
        clip = _clip_de(loc, documento)
        prefijo = f"{ruta} (clip «{clip}»)" if clip else ruta
        lineas.append(f"{prefijo}: {_mensaje(detalle)}")
    return lineas
