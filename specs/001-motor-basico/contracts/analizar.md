# Contrato: `editorvideo analizar` (HU5)

```text
python -m editorvideo analizar PROYECTO [--transcriptor {simulado,whisper_local}] [--forzar]
```

**Efecto**: por cada video de `entrada/originales/`, escribe `trabajo/analisis/<clip>.json`
(ver `data-model.md` §1).

| Situación | Salida | Código |
|---|---|---|
| Correcto | `Analizado: escena.mp4 (7,00 s, 2 escenas)` por clip | 0 |
| El clip no cambió | `Sin cambios: escena.mp4` (no se repite el trabajo, FR-016) | 0 |
| El clip no tiene audio | Transcripción vacía, `tiene_audio: false` (FR-015) | 0 |
| `whisper_local` no está instalado | `Aviso: no hay transcriptor disponible (falta el extra «local»); se sigue sin transcripción ni subtítulos` y `transcripcion: null` | 0 |
| No hay clips | `Error: no hay videos en entrada/originales/` | 1 |
| El archivo no es un video legible | `Error: no se pudo leer «x.mp4» como video` (los demás clips se analizan igual) | 1 |

**Garantías**:

- La duración coincide con ffprobe (±0,05 s).
- El corte de `escena.mp4` se detecta a ±0,2 s de 4,0 s.
- Con `simulado`, la transcripción es fija.
- No modifica `entrada/`.

**Pruebas**:

- El JSON se valida contra el esquema.
- Se compara `duracion_s` contra ffprobe.
- Se comprueba el corte en 4,0 ± 0,2 s.
- `mudo.mp4` sale con `tiene_audio: false`.
- Una segunda ejecución reporta `Sin cambios` y no cambia `generado_en`.
