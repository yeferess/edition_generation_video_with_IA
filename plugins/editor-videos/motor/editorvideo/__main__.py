"""CLI del motor: `python -m editorvideo <subcomando>` (research R1 y R2).

Códigos de salida: 0 correcto; 1 error esperable (mensaje en español, sin traza);
2 uso incorrecto.
"""

import argparse
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path

from editorvideo.errores import ErrorEsperable

# Mensajes de argparse que se muestran al usuario, traducidos al español.
_TRADUCCIONES = [
    (r"^the following arguments are required: (.*)$", r"faltan los argumentos obligatorios: \1"),
    (r"^unrecognized arguments: (.*)$", r"argumentos no reconocidos: \1"),
    (
        r"^argument (.*?): invalid choice: (.*?) \(choose from (.*)\)$",
        r"argumento \1: opción no válida: \2 (elige entre \3)",
    ),
    (r"^argument (.*?): expected one argument$", r"argumento \1: se esperaba un valor"),
    (r"^argument (.*?): invalid (\w+) value: (.*)$", r"argumento \1: valor no válido: \3"),
    (r"^argument (.*?): not allowed with argument (.*)$", r"argumento \1: no se puede usar junto con \2"),
    (r"^ambiguous option: (.*)$", r"opción ambigua: \1"),
]


def _traducir(mensaje: str) -> str:
    for patron, reemplazo in _TRADUCCIONES:
        if re.match(patron, mensaje):
            return re.sub(patron, reemplazo, mensaje)
    return mensaje


class FormatoAyuda(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        # argparse pasa prefix="" al armar el nombre de los subcomandos: hay que respetarlo.
        return super().add_usage(usage, actions, groups, "uso: " if prefix is None else prefix)


class ParserEs(argparse.ArgumentParser):
    """ArgumentParser con la ayuda y los errores en español (RNF-001)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("formatter_class", FormatoAyuda)
        kwargs["add_help"] = False
        super().__init__(*args, **kwargs)
        self._positionals.title = "argumentos posicionales"
        self._optionals.title = "opciones"
        self.add_argument("-h", "--help", action="help", help="muestra esta ayuda y termina")
        self._subcomandos = None

    def agregar_subcomando(self, nombre: str, ayuda: str, descripcion: str | None = None) -> "ParserEs":
        if self._subcomandos is None:
            self._subcomandos = self.add_subparsers(
                title="subcomandos", dest="subcomando", metavar="SUBCOMANDO", parser_class=ParserEs
            )
        return self._subcomandos.add_parser(nombre, help=ayuda, description=descripcion or ayuda)

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {_traducir(message)}\n")


def _crear_proyecto(args) -> None:
    from editorvideo.proyecto import Proyecto

    proyecto = Proyecto(args.proyecto)
    if proyecto.crear():
        print("El proyecto ya existía; se completaron las carpetas que faltaban")
    else:
        print(f"Proyecto creado en {proyecto.raiz}")


def _generar_prueba(args) -> None:
    from editorvideo.prueba import generar

    proyecto = generar(args.proyecto, sobrescribir=args.sobrescribir)
    print(f"Material de prueba generado en {proyecto.raiz}")


def _avisar(avisos: list[str]) -> None:
    for aviso in avisos:
        print(f"Aviso: {aviso}")


def _argumentos_perfil(sub: ParserEs, obligatorio: bool = False) -> None:
    """Argumentos de perfil comunes (contracts/README.md)."""
    from editorvideo.configuracion import cargar_perfiles

    try:
        nombres = ", ".join(cargar_perfiles())
    except ErrorEsperable:
        nombres = "ver config/perfiles-exportacion.yaml"
    sub.add_argument(
        "--perfil", metavar="P", required=obligatorio, help=f"perfil de exportación ({nombres})"
    )
    sub.add_argument("--ancho", metavar="N", type=int, help="ancho en píxeles; solo con el perfil personalizado")
    sub.add_argument("--alto", metavar="N", type=int, help="alto en píxeles; solo con el perfil personalizado")
    sub.add_argument(
        "--modo-encuadre",
        choices=["recortar", "rellenar"],
        help="recortar llena el cuadro; rellenar muestra el clip completo sobre fondo desenfocado",
    )


def _validar(args) -> None:
    from editorvideo.proyecto import Proyecto
    from editorvideo.validar import duracion_plan, validar_plan, validar_seleccion
    from editorvideo.errores import formatear_segundos

    if args.seleccion == bool(args.plan):
        args.parser_subcomando.error("indica un PLAN o --seleccion (uno de los dos)")
    if args.seleccion and (args.perfil or args.ancho or args.alto or args.modo_encuadre):
        args.parser_subcomando.error("con --seleccion el perfil sale de seleccion.json")
    if args.perfil is None and (args.ancho is not None or args.alto is not None):
        args.parser_subcomando.error("--ancho y --alto requieren --perfil personalizado")

    proyecto = Proyecto(args.proyecto)
    if args.seleccion:
        _, ruta, plan, avisos = validar_seleccion(proyecto)
    else:
        ruta = proyecto.resolver_plan(args.plan)
        plan, avisos = validar_plan(proyecto, ruta, args.perfil, args.ancho, args.alto)
    print(
        f"Plan válido: {ruta.name} ({len(plan.clips)} clips, {formatear_segundos(duracion_plan(plan))})"
    )
    _avisar(avisos)


def _seleccionar(args) -> None:
    from editorvideo.proyecto import Proyecto
    from editorvideo.seleccionar import seleccionar

    seleccion, avisos = seleccionar(
        Proyecto(args.proyecto), args.plan, args.perfil, args.ancho, args.alto, args.modo_encuadre
    )
    print(
        f"Selección guardada: plan-{seleccion.plan_id} v{seleccion.plan_version}, "
        f"perfil {seleccion.perfil}, modo {seleccion.modo_encuadre}"
    )
    _avisar(avisos)


def _renderizar(args) -> None:
    from editorvideo.proyecto import Proyecto
    from editorvideo.renderizar import renderizar, resumen

    proyecto = Proyecto(args.proyecto)
    destino, datos, avisos = renderizar(proyecto, sobrescribir=args.sobrescribir)
    _avisar(avisos)
    print(f"Video final: {resumen(destino, proyecto, datos)}")


def _analizar(args) -> None:
    from editorvideo.analizar import analizar
    from editorvideo.proyecto import Proyecto

    analizar(Proyecto(args.proyecto), args.transcriptor, forzar=args.forzar)


def _previsualizar(args) -> None:
    from editorvideo.errores import formatear_segundos
    from editorvideo.previsualizar import previsualizar
    from editorvideo.proyecto import Proyecto

    if args.perfil is None and (args.ancho is not None or args.alto is not None):
        args.parser_subcomando.error("--ancho y --alto requieren --perfil personalizado")
    proyecto = Proyecto(args.proyecto)
    destino, datos, avisos = previsualizar(
        proyecto, args.plan, args.perfil, args.ancho, args.alto, args.modo_encuadre
    )
    _avisar(avisos)
    relativa = destino.relative_to(proyecto.raiz).as_posix()
    duracion = formatear_segundos(round(datos["duracion_s"], 1))
    print(f"Previsualización: {relativa} ({duracion}, {datos['ancho']}x{datos['alto']})")


def construir_parser() -> ParserEs:
    parser = ParserEs(
        prog="editorvideo",
        description="Motor de edición de video: valida planes de edición y los renderiza con FFmpeg.",
    )
    # Cada historia de usuario registra aquí su subcomando.
    sub = parser.agregar_subcomando(
        "crear-proyecto",
        "Crea la carpeta de un proyecto con su estructura.",
        "Crea las carpetas del proyecto que falten. Nunca borra ni sobrescribe archivos existentes.",
    )
    sub.add_argument("proyecto", metavar="PROYECTO", help="carpeta del proyecto (se crea si no existe)")
    sub.set_defaults(funcion=_crear_proyecto)

    sub = parser.agregar_subcomando(
        "generar-prueba",
        "Crea un proyecto con material de prueba sintético.",
        "Crea un proyecto con tres clips sintéticos, una solicitud y un plan de ejemplo. "
        "El resultado es idéntico en cada ejecución.",
    )
    sub.add_argument("proyecto", metavar="PROYECTO", help="carpeta del proyecto (se crea si no existe)")
    sub.add_argument(
        "--sobrescribir",
        action="store_true",
        help="regenera el material de prueba si ya existe; no toca ningún otro archivo",
    )
    sub.set_defaults(funcion=_generar_prueba)

    sub = parser.agregar_subcomando(
        "validar",
        "Valida un plan de edición sin modificarlo.",
        "Valida un plan contra su esquema y contra los clips reales. Con --perfil valida además "
        "el perfil; con --seleccion valida trabajo/seleccion.json y su plan. Nunca modifica nada.",
    )
    sub.add_argument("proyecto", metavar="PROYECTO", help="carpeta del proyecto")
    sub.add_argument(
        "plan", metavar="PLAN", nargs="?", help="nombre en trabajo/planes/ (p. ej. plan-a.v1.json) o ruta"
    )
    _argumentos_perfil(sub)
    sub.add_argument("--seleccion", action="store_true", help="valida la selección guardada y su plan")
    sub.set_defaults(funcion=_validar, parser_subcomando=sub)

    sub = parser.agregar_subcomando(
        "analizar",
        "Analiza cada video de entrada/originales/.",
        "Escribe un análisis por clip en trabajo/analisis/ (duración, escenas y transcripción). "
        "No repite el trabajo si el clip no cambió.",
    )
    sub.add_argument("proyecto", metavar="PROYECTO", help="carpeta del proyecto")
    sub.add_argument(
        "--transcriptor",
        choices=["simulado", "whisper_local"],
        help="proveedor de transcripción; por defecto el de config/modelos.yaml",
    )
    sub.add_argument("--forzar", action="store_true", help="vuelve a analizar aunque el clip no haya cambiado")
    sub.set_defaults(funcion=_analizar)

    sub = parser.agregar_subcomando(
        "previsualizar",
        "Crea una previsualización rápida y de baja resolución de un plan.",
        "Valida el plan y crea salida/propuestas/plan-<id>.mp4 (lado largo de 540 px). Usa el perfil "
        "de la selección guardada para ese plan o, si no hay, instagram_reel con rellenar.",
    )
    sub.add_argument("proyecto", metavar="PROYECTO", help="carpeta del proyecto")
    sub.add_argument("plan", metavar="PLAN", help="nombre en trabajo/planes/ (p. ej. plan-a.v1.json) o ruta")
    _argumentos_perfil(sub)
    sub.set_defaults(funcion=_previsualizar, parser_subcomando=sub)

    sub = parser.agregar_subcomando(
        "seleccionar",
        "Guarda el plan y el perfil elegidos para el render final.",
        "Valida el plan con el perfil y, si todo es válido, guarda trabajo/seleccion.json. "
        "El modo de encuadre por defecto es rellenar.",
    )
    sub.add_argument("proyecto", metavar="PROYECTO", help="carpeta del proyecto")
    sub.add_argument("plan", metavar="PLAN", help="nombre en trabajo/planes/ (p. ej. plan-a.v1.json) o ruta")
    _argumentos_perfil(sub, obligatorio=True)
    sub.set_defaults(funcion=_seleccionar)

    sub = parser.agregar_subcomando(
        "renderizar",
        "Renderiza el video final de la selección guardada.",
        "Valida la selección y su plan y escribe el video final en salida/final/, con el volumen "
        "normalizado. Nunca reemplaza un final existente sin --sobrescribir.",
    )
    sub.add_argument("proyecto", metavar="PROYECTO", help="carpeta del proyecto")
    sub.add_argument("--sobrescribir", action="store_true", help="reemplaza el video final si ya existe")
    sub.set_defaults(funcion=_renderizar)
    return parser


def _registrar_inesperado(args) -> Path | None:
    """Guarda la traza en `<proyecto>/trabajo/registro.txt`; nunca escribe fuera del proyecto."""
    proyecto = getattr(args, "proyecto", None)
    if not proyecto or not Path(proyecto).is_dir():
        return None
    registro = Path(proyecto) / "trabajo" / "registro.txt"
    try:
        registro.parent.mkdir(exist_ok=True)
        with open(registro, "a", encoding="utf-8") as archivo:
            archivo.write(f"--- {datetime.now().isoformat(timespec='seconds')} ---\n")
            archivo.write(traceback.format_exc())
        return registro
    except OSError:
        return None


def _registrar_detalle(args, detalle: str) -> None:
    proyecto = getattr(args, "proyecto", None)
    if not proyecto or not Path(proyecto).is_dir():
        return
    registro = Path(proyecto) / "trabajo" / "registro.txt"
    try:
        registro.parent.mkdir(exist_ok=True)
        with open(registro, "a", encoding="utf-8") as archivo:
            archivo.write(f"--- {datetime.now().isoformat(timespec='seconds')} ---\n{detalle}\n")
    except OSError:
        pass


def main(argv=None, parser: ParserEs | None = None) -> int:
    # UTF-8 siempre: en Windows la salida a una tubería (como la lee Claude) sería cp1252.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")

    parser = parser or construir_parser()
    args = parser.parse_args(argv)
    funcion = getattr(args, "funcion", None)
    if funcion is None:
        parser.error("falta el subcomando")

    try:
        funcion(args)
        return 0
    except ErrorEsperable as error:
        if error.detalle:
            _registrar_detalle(args, error.detalle)
        for linea in error.mensaje.splitlines() or [""]:
            print(f"Error: {linea}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Cancelado por el usuario.", file=sys.stderr)
        return 130
    except Exception:
        registro = _registrar_inesperado(args)
        donde = f" El detalle quedó en «{registro}»." if registro else ""
        print(f"Error inesperado: no se pudo completar la operación.{donde}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
