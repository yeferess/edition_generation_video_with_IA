"""Rutas del proyecto del cliente (docs/plan-consolidado.md §5).

`entrada/` es del cliente: el motor nunca modifica ni borra nada ahí.
"""

from pathlib import Path

from editorvideo.errores import ErrorEsperable


class Proyecto:
    def __init__(self, ruta):
        self.raiz = Path(ruta).expanduser().resolve()

    @property
    def nombre(self) -> str:
        return self.raiz.name

    @property
    def espacio(self) -> Path:
        """Carpeta de trabajo de la empresa: el proyecto vive en `<espacio>/proyectos/<nombre>/`."""
        return self.raiz.parents[1]

    @property
    def entrada(self) -> Path:
        return self.raiz / "entrada"

    @property
    def originales(self) -> Path:
        return self.entrada / "originales"

    @property
    def referencias(self) -> Path:
        return self.entrada / "referencias"

    @property
    def ejemplos_buenos(self) -> Path:
        return self.entrada / "ejemplos" / "buenos"

    @property
    def ejemplos_malos(self) -> Path:
        return self.entrada / "ejemplos" / "malos"

    @property
    def solicitud(self) -> Path:
        return self.entrada / "solicitud.txt"

    @property
    def trabajo(self) -> Path:
        return self.raiz / "trabajo"

    @property
    def analisis(self) -> Path:
        return self.trabajo / "analisis"

    @property
    def planes(self) -> Path:
        return self.trabajo / "planes"

    @property
    def temporal(self) -> Path:
        return self.trabajo / "temporal"

    @property
    def seleccion(self) -> Path:
        return self.trabajo / "seleccion.json"

    @property
    def registro(self) -> Path:
        return self.trabajo / "registro.txt"

    @property
    def salida(self) -> Path:
        return self.raiz / "salida"

    @property
    def propuestas(self) -> Path:
        return self.salida / "propuestas"

    @property
    def final(self) -> Path:
        return self.salida / "final"

    def ruta_analisis(self, archivo: str) -> Path:
        """`trabajo/analisis/<clip>.json`; se conserva la extensión del clip (escena.mp4.json)
        para que `toma.mp4` y `toma.mov` no compartan análisis."""
        return self.analisis / f"{archivo}.json"

    def analisis_vigente(self, archivo: str):
        """El `AnalisisClip` del clip si existe, es válido y su huella coincide (research R5)."""
        from pydantic import ValidationError

        from editorvideo.esquemas.analisis import AnalisisClip

        ruta = self.ruta_analisis(archivo)
        clip = self.originales / archivo
        if not ruta.is_file() or not clip.is_file():
            return None
        try:
            analisis = AnalisisClip.model_validate_json(ruta.read_bytes())
        except (ValidationError, ValueError):
            return None
        estado = clip.stat()
        if (analisis.huella.tamano_bytes, analisis.huella.modificado_ns) != (estado.st_size, estado.st_mtime_ns):
            return None
        return analisis

    def crear(self) -> bool:
        """Crea las carpetas que falten y un `solicitud.txt` vacío si no existe (FR-008).

        Nunca borra ni sobrescribe nada. Devuelve True si el proyecto ya existía.
        """
        if self.raiz.exists() and not self.raiz.is_dir():
            raise ErrorEsperable(f"«{self.raiz}» es un archivo, no una carpeta")
        ya_existia = self.raiz.is_dir()
        carpetas = [
            self.originales,
            self.referencias,
            self.ejemplos_buenos,
            self.ejemplos_malos,
            self.trabajo,
            self.propuestas,
            self.final,
        ]
        for carpeta in carpetas:
            if carpeta.exists() and not carpeta.is_dir():
                raise ErrorEsperable(f"«{carpeta}» es un archivo, no una carpeta")
            carpeta.mkdir(parents=True, exist_ok=True)
        if not self.solicitud.exists():
            # Modo «x»: si apareciera entre la comprobación y la escritura, no se toca.
            try:
                with open(self.solicitud, "x", encoding="utf-8"):
                    pass
            except FileExistsError:
                pass
        return ya_existia

    def resolver_plan(self, argumento: str) -> Path:
        """`PLAN` es un nombre de archivo de `trabajo/planes/` o una ruta a un archivo."""
        en_planes = self.planes / argumento
        if not Path(argumento).is_absolute() and en_planes.is_file():
            return en_planes
        ruta = Path(argumento).expanduser()
        if ruta.is_file():
            return ruta.resolve()
        raise ErrorEsperable(f"no existe el plan «{argumento}» en trabajo/planes/ ni como ruta")
