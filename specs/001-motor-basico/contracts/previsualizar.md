# Contrato: `editorvideo previsualizar` (HU7)

```text
python -m editorvideo previsualizar PROYECTO PLAN [--perfil P [--ancho N --alto N]] [--modo-encuadre M]
```

**Valores por defecto**:

- Si existe `trabajo/seleccion.json` para ese plan, se usan su perfil y su modo.
- Si no, se usan `instagram_reel` y `rellenar`.

**Efecto**:

1. Valida (principio II). Si falla, no se crea ningún video.
2. Escribe `salida/propuestas/plan-<id>.mp4` y lo sobrescribe si existe.

| Situación | Salida | Código |
|---|---|---|
| Correcto | `Previsualización: salida/propuestas/plan-a.mp4 (10,0 s, 304x540)` | 0 |
| Subtítulos activados sin transcripción | `Aviso: no hay transcripción; la previsualización va sin subtítulos` | 0 |
| Clip con orientación distinta | `Aviso: …se ajustará rellenando…` | 0 |
| Plan inválido | Los errores de `validar` | 1 |
| Hay subtítulos que incrustar y FFmpeg no tiene el filtro `subtitles` | `Error: tu FFmpeg no puede incrustar subtítulos (…libass)` y las dos salidas: instalar la versión completa de FFmpeg o pedir el video sin subtítulos (nueva versión del plan con `subtitulos.activado: false`). No se crea ningún archivo | 1 |
| Falla FFmpeg | `Error: no se pudo crear la previsualización (detalle en trabajo/registro.txt)` | 1 |

**Garantías**:

- Lado corto ≤ 540 px y el otro lado par.
- Duración = suma de los tramos (±0,1 s).
- Subtítulos incrustados si el plan los activa.
- Tarda ≤ 1/3 del render final del mismo plan (FR-020).
- La normalización de volumen se hace en una sola pasada.
