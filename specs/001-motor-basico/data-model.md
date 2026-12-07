# Modelo de datos: Motor básico de edición

Este modelo parte de `docs/plan-consolidado.md` §6 y se limita a lo que usa la feature 1.

- Todos los modelos son Pydantic v2 con `extra="forbid"`: un campo desconocido es un error que
  nombra el campo.
- Cada documento JSON lleva `version_esquema`, que en la feature 1 vale `1`.
- Los nombres de campos están en español, sin tildes ni ñ (principio VII).

Campos de §6 que **no** entran en la feature 1:

| Campo | Feature |
|---|---|
| `volumen_medio_lufs` del análisis | 3 |
| `limpieza` (6.2) | 2 |
| `rostro` (6.3) | 6 |
| `gancho` del plan | 2 |
| `referencia_modelo` y `cercania_modelo` del plan | 4 |
| `musica` y `efectos` del plan | 3 |
| `graficos` del plan | 6 |
| `generados` del plan | 8 |
| `exportacion` del plan | reemplazado por `seleccion.json` |
| Perfil de estilo (6.6) | 4 |
| Guía de estilo del cliente (6.7) | 5 |
| Catálogo de audio (6.8) | 3 |

Una feature posterior que agregue campos sube `version_esquema`.

---

## 1. AnalisisClip — `trabajo/analisis/<clip>.json`

| Campo | Tipo | Reglas |
|---|---|---|
| `version_esquema` | int | `1` |
| `archivo` | str | Nombre del clip, relativo a `entrada/originales/` |
| `duracion_s` | float | > 0; de `format.duration` de ffprobe (FR-012) |
| `fps` | float | > 0 |
| `ancho`, `alto` | int | > 0 |
| `tiene_audio` | bool | `false` si el clip no tiene flujo de audio |
| `transcripcion` | Transcripcion \| null | `null` si no hay transcriptor disponible (ver `aviso`) |
| `escenas` | list[Escena] | Al menos una escena; cubren `[0, duracion_s]` en orden |
| `aviso` | str \| null | Mensaje en español cuando falta una capacidad opcional (principio III) |
| `huella` | Huella | **Agregado respecto a §6.1**; necesario para FR-016 |
| `generado_en` | datetime (ISO 8601, con zona) | |

**Transcripcion**: `proveedor` (`simulado` \| `whisper_local`), `idioma` (str, p. ej. `es`) y
`segmentos`, una lista de Segmento.

- Si el clip no tiene audio, `segmentos` queda vacío (FR-015).

**Segmento**: `inicio`, `fin` (float, 0 ≤ inicio < fin ≤ duracion_s), `texto` (str no vacío) y
`palabras` (list[Palabra], opcional en la feature 1; `whisper_local` la llena).

**Palabra**: `inicio`, `fin`, `texto` y `confianza` (0–1).

**Escena**: `inicio`, `fin` (float, inicio < fin). Los cortes son los límites entre escenas
consecutivas.

**Huella**: `tamano_bytes` (int) y `modificado_ns` (int).

- Si coinciden con el archivo actual y con `version_esquema`, `analizar` no repite el trabajo.

---

## 2. PlanEdicion — `trabajo/planes/plan-<id>.v<n>.json`

| Campo | Tipo | Reglas |
|---|---|---|
| `version_esquema` | int | `1` |
| `id` | str | Minúsculas y dígitos, 1–20 caracteres (p. ej. `a`) |
| `version` | int | ≥ 1; en la feature 1 se escribe a mano |
| `basado_en` | int \| null | Versión anterior; null en v1 |
| `titulo` | str | No vacío |
| `enfoque` | str \| null | 1–2 frases |
| `justificacion` | str \| null | |
| `duracion_objetivo_s` | float \| null | > 0; informativo en la feature 1 |
| `clips` | list[TramoClip] | Al menos 1; en orden de reproducción |
| `subtitulos` | Subtitulos | Por defecto `{activado: false}` |
| `renderizador` | literal `ffmpeg` | Único valor en la feature 1 |

**TramoClip**: `archivo`, `desde`, `hasta`, `origen` y `nota`.

- **`archivo`**: str, relativo a `entrada/originales/`, sin `..`.
- **`desde`**: float ≥ 0.
- **`hasta`**: float.
- **`origen`**: `sugerido` \| `manual`; por defecto `manual`.
- **`nota`**: str \| null.

**Subtitulos**: `activado` (bool) y `modo` (literal `frase`).

- El modo `palabra` y los campos `resaltar_palabra_actual`, `estilo`, `posicion` y `tamano`
  llegan con las features 2 y 6.
- En la feature 1 el estilo es fijo: el predeterminado de la clarificación (FR-026).

### Reglas de validación (FR-018)

Primero se valida el esquema y después se compara contra los archivos reales. Cada error nombra
el campo y el clip.

| Regla | Mensaje (ejemplo) |
|---|---|
| El archivo del clip existe en `entrada/originales/` | `clips[1].archivo: no existe el clip «toma 2.mp4» en entrada/originales/` |
| `hasta > desde` | `clips[0].hasta (clip «escena.mp4»): debe ser mayor que desde (3,0 s)` |
| `hasta ≤ duración del clip` (+0,001 s de tolerancia) | `clips[0].hasta (clip «escena.mp4»): 9,0 s supera la duración del clip (7,0 s)` |

- La duración se toma del análisis si existe y está vigente; si no, se consulta a ffprobe.
- La validación nunca escribe el plan (FR-019).
- **Aviso, no error**: un clip cuya orientación no coincide con la del perfil se rellena
  (clarificación 1).

---

## 3. Seleccion — `trabajo/seleccion.json`

| Campo | Tipo | Reglas |
|---|---|---|
| `version_esquema` | int | `1` |
| `plan_id` | str | Debe existir `trabajo/planes/plan-<plan_id>.v<plan_version>.json` |
| `plan_version` | int | ≥ 1 |
| `perfil` | str | Clave existente en `perfiles-exportacion.yaml` |
| `ancho`, `alto` | int \| null | Obligatorios solo con `personalizado`: pares y > 0 |
| `modo_encuadre` | `recortar` \| `rellenar` | Por defecto `rellenar` |
| `elegido_en` | datetime (ISO 8601) | |

**Reglas de validación** (FR-018), compartidas con `--perfil`, `--ancho` y `--alto` de
`validar` y `previsualizar`:

| Regla | Mensaje (ejemplo) |
|---|---|
| El perfil existe | `perfil: «youtube» no existe; perfiles disponibles: instagram_reel, instagram_carrusel, tiktok, personalizado` |
| Con `personalizado`: ancho y alto pares y > 0 | `ancho: 1081 debe ser par y mayor que 0` |
| Sin `personalizado` no se aceptan `ancho` ni `alto` | |

**Transiciones**: no hay estados. `seleccionar` sobrescribe la selección vigente, y `renderizar`
exige que exista (FR-028).

---

## 4. PerfilExportacion — `config/perfiles-exportacion.yaml`

| Clave | `ancho` | `alto` | `fps` | Notas |
|---|---|---|---|---|
| `instagram_reel` | 1080 | 1920 | 30 | |
| `instagram_carrusel` | 1080 | 1350 | 30 | |
| `tiktok` | 1080 | 1920 | 30 | |
| `personalizado` | — | — | 30 | ancho y alto vienen de la selección |

Campos comunes a todos los perfiles:

- `codec_video: h264`
- `pix_fmt: yuv420p`
- `codec_audio: aac`
- `audio_kbps: 192`
- `audio_hz: 48000`
- `faststart: true`

Las zonas seguras (§7) llegan con la feature 6.

**Orientación** (calculada, no guardada): vertical si alto > ancho, horizontal si ancho > alto,
y cuadrado si son iguales.

---

## 5. ConfiguracionModelos — `config/modelos.yaml`

```yaml
transcripcion:
  proveedor: whisper_local   # whisper_local | simulado
  modelo: small
  dispositivo: cpu
  idioma: es
```

El argumento `--transcriptor` de `analizar` tiene prioridad sobre este archivo.

## 6. Configuración de la empresa (solo lectura parcial)

De `<espacio>/config/empresa.yaml`, si existe, la feature 1 solo lee
`loudness_objetivo_lufs` (float; por defecto −14). `<espacio>` es la carpeta dos niveles por
encima del proyecto, `proyectos/<nombre>/`. Ninguna otra clave se usa en esta feature.

---

## 7. Archivos derivados (sin modelo propio)

| Archivo | Nombre | Regla |
|---|---|---|
| Previsualización | `salida/propuestas/plan-<id>.mp4` | Se sobrescribe sin preguntar: no es una entrega |
| Video final | `salida/final/<proyecto>_<perfil>_plan-<id>_v<version>.mp4` | `<proyecto>` es el nombre de la carpeta del proyecto. Si existe, solo se sobrescribe con `--sobrescribir` (FR-023, FR-029) |
| Temporales | `trabajo/temporal/` | `.ass` y archivos intermedios; se borran al terminar |
| Registro | `trabajo/registro.txt` | Detalles técnicos de errores inesperados (R2) |

## Relaciones

```text
Proyecto 1─* Clip (entrada/originales) 1─1 AnalisisClip
Proyecto 1─* PlanEdicion ─* TramoClip ─→ Clip
Proyecto 1─0..1 Seleccion ─→ PlanEdicion (id + versión) y PerfilExportacion
Seleccion + PlanEdicion ─→ Video final;  PlanEdicion + perfil ─→ Previsualización
```
