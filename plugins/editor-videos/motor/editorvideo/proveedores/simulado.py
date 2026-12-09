"""Transcriptor simulado: texto fijo según el nombre del clip, para las pruebas (research R11)."""

from pathlib import Path

from editorvideo.esquemas.analisis import Segmento, Transcripcion

FRASES = [
    "Hola, bienvenidos a este video.",
    "Hoy les quiero mostrar algo especial.",
    "Esto es lo que hacemos todos los días.",
    "Gracias por acompañarnos hasta aquí.",
    "No olviden seguirnos para ver más.",
    "Así se ve desde otro ángulo.",
    "Este es el momento más importante.",
]
# Frases de 2 s separadas por 0,5 s, empezando en 0,5 s.
INICIO_S, DURACION_S, PAUSA_S = 0.5, 2.0, 0.5


class TranscriptorSimulado:
    nombre = "simulado"

    def transcribir(self, ruta, idioma: str, duracion_s: float, tiene_audio: bool) -> Transcripcion:
        if not tiene_audio:
            return Transcripcion(proveedor=self.nombre, idioma=idioma, segmentos=[])
        # Suma de bytes del nombre: estable entre ejecuciones (hash() cambia en cada proceso).
        primera = sum(Path(ruta).name.encode("utf-8")) % len(FRASES)
        tiempos = []
        inicio = INICIO_S
        while inicio + DURACION_S <= duracion_s:
            tiempos.append((inicio, inicio + DURACION_S))
            inicio += DURACION_S + PAUSA_S
        if not tiempos:  # clip muy corto: una sola frase dentro de su duración
            tiempos.append((round(duracion_s * 0.1, 3), round(duracion_s * 0.9, 3)))
        segmentos = [
            Segmento(inicio=i, fin=f, texto=FRASES[(primera + n) % len(FRASES)])
            for n, (i, f) in enumerate(tiempos)
        ]
        return Transcripcion(proveedor=self.nombre, idioma=idioma, segmentos=segmentos)
