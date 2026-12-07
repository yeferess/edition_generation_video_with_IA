# Contrato: `editorvideo generar-prueba` (HU4)

```text
python -m editorvideo generar-prueba PROYECTO
```

**Efecto**: hace lo mismo que `crear-proyecto` y además escribe:

| Archivo | Contenido |
|---|---|
| `entrada/originales/escena.mp4` | 1280x720, 7 s: `testsrc` (0–4 s) y luego `smptebars` (4–7 s); tono de 440 Hz. Corte en **4,0 s** |
| `entrada/originales/vertical.mp4` | 720x1280, 5 s, `testsrc2`; tono de 660 Hz |
| `entrada/originales/mudo.mp4` | 1280x720, 3 s, sin audio |
| `entrada/solicitud.txt` | Solicitud de ejemplo en español |
| `trabajo/planes/plan-a.v1.json` | Plan válido: `escena.mp4` 1–6 s, `vertical.mp4` 0–3 s y `mudo.mp4` 0–2 s; subtítulos activados |

| Situación | Salida | Código |
|---|---|---|
| Correcto | `Material de prueba generado en PROYECTO` | 0 |
| Falta ffmpeg | `Error: no se encontró ffmpeg; ejecuta la verificación del entorno` | 1 |
| Los archivos ya existen | Se regeneran: son archivos de prueba conocidos | 0 |

**Garantía**: el resultado es idéntico en cada ejecución (FR-010). Ver research R10.

**Pruebas**:

- Dos ejecuciones dan el mismo SHA-256 en cada archivo.
- `validar PROYECTO plan-a.v1.json` sale con 0.
