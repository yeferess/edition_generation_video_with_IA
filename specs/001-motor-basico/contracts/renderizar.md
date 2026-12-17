# Contrato: `editorvideo renderizar` (HU8)

```text
python -m editorvideo renderizar PROYECTO [--sobrescribir]
```

**Entrada**: `trabajo/seleccion.json`, el plan al que apunta y, si existe, el
`loudness_objetivo_lufs` de `<espacio>/config/empresa.yaml`.

**Efecto**:

1. Valida la selección y el plan.
2. Escribe `salida/final/<proyecto>_<perfil>_plan-<id>_v<version>.mp4` (FR-023).

| Situación | Salida | Código |
|---|---|---|
| Correcto | `Video final: salida/final/Proyecto Ñandú_instagram_reel_plan-a_v1.mp4 (1080x1920, 10,0 s, −14,0 LUFS)` | 0 |
| No hay selección | `Error: no hay selección guardada; primero elige un plan y un perfil (seleccionar)` (FR-028) | 1 |
| El final ya existe y no se pasa `--sobrescribir` | `Error: ya existe «…_v1.mp4»; usa --sobrescribir para reemplazarlo` (FR-029) | 1 |
| El final ya existe y se pasa `--sobrescribir` | Se reemplaza | 0 |
| Subtítulos sin transcripción | `Aviso: no hay transcripción; el video va sin subtítulos` | 0 |
| Clip con orientación distinta | `Aviso: …se ajustará rellenando…` (FR-021) | 0 |
| Hay subtítulos que incrustar y FFmpeg no tiene el filtro `subtitles` | `Error: tu FFmpeg no puede incrustar subtítulos (…libass)` y las dos salidas: instalar la versión completa de FFmpeg o pedir el video sin subtítulos (nueva versión del plan con `subtitulos.activado: false`). No se crea ningún archivo | 1 |
| Selección o plan inválidos | Los errores de `validar` | 1 |

**Garantías** (las comprueba ffprobe o ebur128 en las pruebas):

- Dimensiones exactas del perfil: 1080x1920, 1080x1350 o el tamaño personalizado.
- `h264`, `aac`, `yuv420p`, `moov` al inicio (`+faststart`).
- Duración = suma de los tramos (±0,1 s).
- `recortar` llena el cuadro sin franjas.
- `rellenar` muestra el clip completo sobre un fondo desenfocado.
- Subtítulos incrustados en la imagen.
- Volumen integrado en el objetivo ±1 LUFS (por defecto −14).
- Funciona con rutas con espacios y acentos.
- El render escribe primero en `trabajo/temporal/` y luego mueve el archivo a `salida/final/`.
  Si falla, no queda ningún final a medias.
- Rendimiento: ≤ 2 min por minuto de video en el equipo de referencia (FR-031, prueba
  `lento`).
