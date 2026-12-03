# Plan consolidado — Plugin `editor-videos`

> Documento de traspaso. Resume TODAS las decisiones tomadas en la fase de diseño
> (chat de planificación, 2026-12-02). Es el insumo técnico para `/speckit.plan`.
> Si algo aquí contradice la constitución, manda la constitución.

## 1. Qué es

Plugin para Claude (Cowork y Claude Code) que edita videos **ya grabados** a partir
de una solicitud en texto. Lo usa un cliente final desde la app de Claude, en su
propio computador (Windows o macOS).

Flujo de la fase 1:

```
material original + solicitud del cliente
  -> análisis
  -> 3 planes de edición (JSON)
  -> validación + revisión contra ejemplos malos
  -> 3 previsualizaciones
  -> el cliente elige uno por chat
  -> pregunta plataforma y formato
  -> render final
```

## 2. Principio de arquitectura

**Separar "qué hacer" de "cómo hacerlo".**

- Claude (vía skills) produce un **PLAN DE EDICIÓN en JSON**.
- El plan se valida con **Pydantic** antes de cualquier render.
- Un **renderizador separado** (Python + FFmpeg) lo ejecuta siempre igual.
- El esquema del plan es el **contrato** entre la parte probabilística (Claude)
  y la determinista (Python). Es la especificación ejecutable del proyecto.

## 3. Hechos de la documentación de plugins (verificados el 2026-12-02)

Fuentes: code.claude.com/docs/en/plugins, /plugins-reference y
claude.com/docs/plugins/platform-support.

- Manifiesto en `.claude-plugin/plugin.json`; solo `name` es obligatorio. Todo lo
  demás (skills/, commands/, etc.) va en la raíz del plugin, no dentro de `.claude-plugin/`.
- **Prohibido `bin/` en la raíz**: Cowork y claude.ai se niegan a instalar el plugin.
- `${CLAUDE_PLUGIN_ROOT}`: ruta del plugin instalado. Cambia con cada actualización:
  no escribir estado ahí.
- `${CLAUDE_PLUGIN_DATA}`: `~/.claude/plugins/data/<id>/`, persiste entre
  actualizaciones. Aquí van el venv de Python, modelos de Whisper y cachés globales.
- Estas variables **no existen en el entorno del Bash tool**. Hay que escribir
  `${CLAUDE_PLUGIN_ROOT}` en el cuerpo del SKILL.md / comando; Claude Code lo sustituye
  al cargar el contenido.
- Comandos en Cowork: se ejecutan como `/editor-videos:editar`. En chat de claude.ai
  los comandos cargan como skills.
- Agentes y hooks: cargan en Cowork y Claude Code; se ignoran en chat.
- Límite en Cowork/claude.ai: 5.000 archivos y 200 MB por plugin. No empaquetar
  FFmpeg, modelos ni Node.
- Nombre: no puede empezar por `claude-` ni `anthropic-`. Elegido: `editor-videos`.
- Validar con `claude plugin validate <ruta>`; probar en sesión con
  `claude --plugin-dir <ruta>`.
- `CLAUDE.md` dentro de la carpeta del plugin no se carga (y el validador avisa).
- Cowork puede ejecutar el código en su propio entorno aislado → probar al menos
  una vez allí (subir zip del plugin).

## 4. Estructura del repositorio

```text
editor-videos-repo/
├── .claude-plugin/marketplace.json      # para instalar desde GitHub
├── .specify/  specs/                     # SDD (Spec Kit) — fuera del plugin
├── docs/                        # estos documentos
├── CLAUDE.md                             # contexto para Claude Code (raíz del repo)
└── plugins/editor-videos/
    ├── .claude-plugin/plugin.json
    ├── commands/
    │   ├── editar.md                     # orquesta el flujo completo
    │   ├── cerrar-sesion.md
    │   └── revertir-estilo.md
    ├── skills/
    │   ├── analizar-material/SKILL.md
    │   ├── planificar-edicion/
    │   │   ├── SKILL.md
    │   │   └── referencia/esquema-plan.md   # generado desde Pydantic + ejemplo
    │   └── renderizar-y-exportar/SKILL.md
    ├── config/
    │   ├── perfiles-exportacion.yaml
    │   ├── modelos.yaml
    │   └── plantillas/                   # empresa.yaml, estilo-cliente.md, urls.yaml,
    │                                     # nota.md, catalogo.yaml, hyperframes/
    ├── scripts/
    │   ├── verificar_entorno.py          # SOLO biblioteca estándar
    │   └── instalar.py                   # venv en ${CLAUDE_PLUGIN_DATA}
    ├── motor/
    │   ├── pyproject.toml                # extras: [local] faster-whisper, [tempo] librosa
    │   └── editorvideo/                  # CLI: python -m editorvideo <subcomando>
    │       ├── __main__.py
    │       ├── esquemas/                 # plan, analisis, estilo, graficos, catalogo,
    │       │                             # referencias, memoria
    │       ├── proyecto.py
    │       ├── ffmpeg.py                 # localizar/ejecutar ffmpeg y ffprobe, rutas Win/mac
    │       ├── proveedores/
    │       │   ├── base.py               # Transcriptor, Renderizador, GeneradorImagen, GeneradorVideo
    │       │   ├── whisper_local.py      # faster-whisper
    │       │   ├── whisper_openai.py     # OPENAI_API_KEY desde entorno
    │       │   ├── simulado.py           # transcriptor falso para pruebas
    │       │   ├── render_ffmpeg.py
    │       │   ├── render_hyperframes.py
    │       │   ├── imagen_ia.py          # stub (NoImplementado)
    │       │   ├── video_ia.py           # stub (NoImplementado)
    │       │   └── registro.py           # lee modelos.yaml
    │       ├── analizar.py
    │       ├── escenas.py                # filtro scdet de FFmpeg
    │       ├── extraer_estilo.py
    │       ├── referencias_url.py        # cascada de URLs
    │       ├── temporal.py               # carpeta temporal con borrado garantizado
    │       ├── audio/catalogo.py  audio/tempo.py  audio/mezcla.py
    │       ├── subtitulos.py             # transcripción -> .ass en la línea de tiempo del plan
    │       ├── perfiles.py               # recortar / rellenar / personalizado
    │       ├── componer_hyperframes.py   # plan -> composición HTML desde plantillas
    │       ├── validar.py
    │       ├── revisar.py
    │       ├── previsualizar.py
    │       ├── renderizar.py
    │       ├── memoria.py
    │       └── prueba.py                 # genera material de prueba
    ├── tests/
    └── README.md
```

## 5. Carpeta de trabajo del cliente (fuera del plugin)

```text
mi-espacio/
├── config/empresa.yaml                   # marca, tono, tipografía, colores, duración objetivo,
│                                         # loudness objetivo, opciones referencias_url
├── audio/musica/  audio/efectos/  audio/catalogo.yaml
├── memoria/estilo-cliente.md  memoria/estilo-cliente.anterior.md
└── proyectos/<nombre>/
    ├── entrada/
    │   ├── originales/
    │   ├── referencias/                  # archivos, <nombre>.nota.md, urls.yaml
    │   ├── ejemplos/buenos/  ejemplos/malos/
    │   └── solicitud.txt
    ├── trabajo/
    │   ├── analisis/  perfiles-estilo/  cache-urls/  temporal-urls/
    │   ├── planes/plan-a.json plan-b.json plan-c.json
    │   ├── revision/reglas.json
    │   └── seleccion.json
    └── salida/propuestas/  salida/final/
```

## 6. Modelos de datos (borrador para `data-model.md`)

### 6.1 Análisis por clip — `trabajo/analisis/<clip>.json`
- `archivo`, `duracion_s`, `fps`, `ancho`, `alto`, `tiene_audio`
- `volumen_medio_lufs`
- `transcripcion`: `{ proveedor, idioma, segmentos: [{inicio, fin, texto, palabras?}] }`
- `escenas`: `[{inicio, fin}]`
- `version_esquema`, `generado_en`

### 6.2 Plan de edición — `trabajo/planes/plan-<id>.json`
- `version_esquema`, `id` (a|b|c), `titulo`, `enfoque` (1–2 frases), `justificacion`
- `duracion_objetivo_s`
- `clips`: `[{ archivo, desde, hasta, nota? }]` en orden de aparición
- `subtitulos`: `{ activado, estilo: estatico|animado, posicion, tamano }`
- `musica`: `{ pista_id | null, volumen_db, ducking, alinear_al_beat }`
- `efectos`: `[{ efecto_id, en_s, volumen_db }]`
- `graficos`: `{ titulos: [{texto, desde, hasta}], textos_en_pantalla: [...],
  transiciones: [{entre: [i, i+1], tipo, duracion_s}], intro?, outro? }`
- `renderizador`: `ffmpeg | hyperframes` (predeterminado `ffmpeg`)
- `exportacion`: `null` hasta que el cliente elige (ver seleccion.json)

### 6.3 Selección — `trabajo/seleccion.json`
- `plan_id`, `perfil` (`instagram_reel` | `instagram_carrusel` | `tiktok` | `personalizado`),
  `ancho?`, `alto?` (solo personalizado, números pares), `modo_encuadre` (`recortar` | `rellenar`),
  `elegido_en`

### 6.4 Perfil de estilo — `trabajo/perfiles-estilo/<id>.json`
- `tipo`: `referencia | ejemplo_bueno | ejemplo_malo`
- `fuente`: `archivo | url | url-medida`
- Medidos (vacíos si `fuente: url`): `cortes_por_minuto`, `duracion_media_plano_s`,
  `tempo_bpm`, `volumen_medio_lufs`
- `fotogramas` (solo `archivo`; para URL se borran y se guarda `descripcion_visual` en texto)
- `transcripcion`, `nota: { me_gusta, quiero_usar, no_usar, motivo? }` (motivo obligatorio en malos)
- Para URL: `url`, `metadatos` (título, descripción, hashtags, autor, duración, capítulos),
  `nivel_alcanzado`, `descargado_y_borrado: { valor, fecha }`

### 6.5 Catálogo de audio — `audio/catalogo.yaml`
Una entrada por pista: `id, archivo, tipo (musica|efecto), animo, bpm, duracion_s, licencia`.
Comando `catalogar` completa duración y BPM automáticamente.

### 6.6 Memoria — encabezado de `estilo-cliente.md`
```markdown
---
version: 3
fecha: 2026-12-02
estado: probada   # probada | sin probar
---
```

## 7. Perfiles de exportación — `config/perfiles-exportacion.yaml`

| Plataforma | Formato | Resolución |
|---|---|---|
| instagram | reel | 1080x1920 |
| instagram | carrusel | 1080x1350 |
| tiktok | video | 1080x1920 |
| personalizado | — | ancho x alto (pares) |

Modos de encuadre: `recortar` (centro) y `rellenar` (fondo desenfocado).
Salida final: H.264 + AAC, `yuv420p`, `+faststart`. Loudness objetivo configurable
(predeterminado −14 LUFS integrado).

## 8. Proveedores — `config/modelos.yaml`

| Capacidad | Opciones | Predeterminado |
|---|---|---|
| transcripción | `whisper_local` (faster-whisper), `whisper_openai`, `simulado` | `whisper_local`, modelo `small`, CPU |
| render | `ffmpeg`, `hyperframes` | `ffmpeg` |
| imagen_ia | stub | desactivado |
| video_ia | stub | desactivado |

Llaves de API solo desde variables de entorno (`OPENAI_API_KEY`).
Si `hyperframes` falla o no está instalado → caer a `ffmpeg` y avisar al cliente.

## 9. Audio

- Biblioteca local `audio/musica/` y `audio/efectos/` + catálogo YAML.
- Mezcla FFmpeg: ducking (`sidechaincompress`) de la música bajo la voz, efectos en los
  tiempos del plan, normalización (`loudnorm`).
- Tempo con librosa (dependencia **opcional**; sin ella no hay alineación al beat, el
  resto funciona).
- No se genera música por IA en esta fase.

## 10. Referencias y ejemplos

- Cada video en `referencias/` y `ejemplos/` puede tener `<nombre>.nota.md`
  (`me_gusta`, `quiero_usar`, `no_usar`; en `malos` además `motivo`).
- `extraer-estilo` produce un perfil por video.
- Ejemplos malos → reglas explícitas en `trabajo/revision/reglas.json`:
  - medibles (p. ej. "cortes por minuto > X") → las comprueba `revisar.py`
  - cualitativas (p. ej. "sin transiciones de barrido") → las revisa Claude en el skill
- Nunca se pasa un ejemplo malo al planificador como modelo a imitar.

## 11. Referencias por URL (decisión final)

Objetivo: **obtener la máxima información de cada URL** (siempre de terceros; el
contenido del cliente llega como archivo). Cascada; cada paso que falla se salta sin error:

1. **Caché** (`trabajo/cache-urls/`, `cache_dias` configurable).
2. **Metadatos sin descarga**: yt-dlp `--dump-json --skip-download`.
3. **Subtítulos** oficiales/automáticos en texto, sin descargar el video.
4. **Página**: Claude lee el texto visible; en webs normales (no plataformas de video)
   captura del aspecto visual vía Hyperframes.
5. **Descarga temporal para medir** (si `descarga_temporal: true`):
   - ≤ 480p a `trabajo/temporal-urls/<hash>/`
   - análisis completo (cortes/min, duración de plano, tempo, volumen, transcripción, fotogramas)
   - Claude escribe `descripcion_visual` a partir de los fotogramas
   - opcional: `/reverse-any-video` de Hyperframes para extraer estructura
   - **borrado en `finally`** de video, audio y fotogramas, y verificación de carpeta vacía
6. Se guarda solo texto y números en `trabajo/perfiles-estilo/`.

Marcas: `fuente: url` (cualitativa) | `fuente: url-medida` (datos medidos, mismo peso que archivo).
Sin cookies, contraseñas ni sesiones de navegador. Si exige login: quedarse en el nivel
alcanzado y avisar.

```yaml
# config/empresa.yaml
referencias_url:
  descarga_temporal: true
  resolucion_max: 480
  duracion_max_min: 10
  cache_dias: 30
```

Nota: las condiciones de uso de YouTube/Instagram/TikTok no permiten descargar
contenido; por eso la descarga es configurable y la decide la empresa.
`verificar_entorno.py` avisa si yt-dlp está desactualizado.

## 12. Hyperframes (segundo renderizador)

Framework de HeyGen (Apache 2.0) que convierte HTML/CSS/animaciones en MP4 deterministas
vía Chrome sin interfaz + FFmpeg. Requiere **Node.js ≥ 22.19** y FFmpeg.

Uso en este proyecto:
- Proveedor `render: hyperframes`, opcional. FFmpeg siempre como respaldo.
- **Render híbrido**: FFmpeg corta clips (`desde/hasta`) y mezcla audio →
  `componer_hyperframes.py` arma la composición desde plantillas con clips + capas gráficas →
  `npx hyperframes render` → FFmpeg une audio y aplica el perfil.
- Previews con FFmpeg; tramos con gráficos animados se previsualizan en Hyperframes.
- Llamada por CLI (`npx hyperframes`), sin depender de su plugin.
- `hyperframes cloud render` **desactivado** (enviaría material del cliente a un tercero).
- TTS y medios generados por IA: fase futura.

**Pendiente de verificar con una prueba técnica (tarea 0 de la feature 6):**
1. ¿Existe atributo de recorte/desplazamiento de la fuente en `<video>`? (no documentado)
2. ¿La CLI funciona en Windows y macOS?
3. ¿Puede exportar con canal alfa? (si sí: capas encima con FFmpeg, más rápido)
4. Flags de resolución/fps/calidad y tiempo de render por minuto de video.

## 13. Memoria entre sesiones

- `memoria/estilo-cliente.md` (vigente) y `memoria/estilo-cliente.anterior.md`
  (última versión que funcionó). Sin historial de sesiones.
- `/cerrar-sesion`:
  1. Resumen en chat (tema iterado, qué gustó, lo más importante). No se guarda.
  2. Pregunta si el video final funcionó → si sí, vigente pasa a `probada`.
  3. Propone cambios a la guía con antes/después y pide confirmación.
  4. Al confirmar: si vigente es `probada` → copiar a `.anterior.md` (sobrescribe) y escribir
     la nueva como `sin probar`. Si vigente es `sin probar` → NO tocar la anterior; solo
     reemplazar vigente.
  5. Guía corta: fusionar reglas repetidas, eliminar obsoletas.
- `/revertir-estilo`: intercambia vigente y anterior con confirmación; si no hay anterior,
  informa y no hace nada.
- `planificar-edicion` lee siempre `estilo-cliente.md`, nunca la anterior (salvo al revertir).
- Toda la lógica de versión/estado en `memoria.py` (determinista); los comandos solo
  muestran, confirman y llaman al script.

## 14. Verificación de entorno

`scripts/verificar_entorno.py` (solo stdlib): Python ≥ 3.10, ffmpeg/ffprobe en PATH,
venv instalado, paquetes, yt-dlp actualizado, Node ≥ 22.19 y Chrome (solo si se usa
Hyperframes, con render de prueba de 2 s). Explica cómo instalar lo que falte en
Windows (winget), macOS (Homebrew) y Linux (para el entorno de Cowork).

## 15. Riesgos conocidos

1. Entorno de ejecución de Cowork puede no ser el SO del cliente → probar allí.
2. librosa pesada (numba) en Windows → opcional.
3. faster-whisper descarga el modelo en el primer uso → a `${CLAUDE_PLUGIN_DATA}`.
4. Filtro `subtitles` de FFmpeg y rutas de Windows (letra de unidad, `\`, `:`) →
   escribir el `.ass` en ruta relativa y ejecutar FFmpeg con `cwd` en esa carpeta.
5. Rutas con espacios y acentos (p. ej. `Mis Videos/Entrevista Ñandú.mp4`) → caso de prueba obligatorio.
6. Un video de prueba con `testsrc` + tono no tiene voz → la transcripción real no se puede
   probar con él; se usa el proveedor `simulado` en pruebas automáticas.
7. yt-dlp se rompe cuando las plataformas cambian → actualizar seguido.

## 16. Hoja de ruta por features (una spec por feature)

| # | Feature | Entrega verificable |
|---|---|---|
| 1 | Motor básico | Verificar entorno, proyecto, material de prueba, analizar, validar plan, previsualizar y renderizar con FFmpeg y perfiles. Esqueleto del plugin que pasa `claude plugin validate`. |
| 2 | Planificación y `/editar` | Skills `analizar-material`, `planificar-edicion`, `renderizar-y-exportar`; 3 planes válidos y distintos; selección por chat; pregunta de plataforma/formato. Evals del plugin. |
| 3 | Audio | Catálogo, `catalogar`, ducking, efectos con marca de tiempo, normalización, tempo opcional. |
| 4 | Estilo y referencias | `extraer-estilo`, notas `.nota.md`, ejemplos buenos/malos, reglas, revisor, cascada de URLs. |
| 5 | Memoria | `/cerrar-sesion`, `/revertir-estilo`, versionado vigente/anterior. |
| 6 | Hyperframes | Prueba técnica (tarea 0), `graficos` en el esquema, proveedor `render_hyperframes`, respaldo a FFmpeg. |

## 17. Cómo se prueba cada tipo de pieza

- **Motor Python (determinista):** cada criterio de aceptación → prueba pytest.
- **Skills y comandos (no deterministas):** propiedades que deben cumplirse siempre,
  medidas con evals del plugin (`evals/`) ejecutando varias veces. Ejemplos:
  los 3 planes pasan `validar`; son distintos entre sí; ninguno viola reglas de ejemplos
  malos; `/editar` pregunta plataforma antes de renderizar; `planificar` nunca lee
  `estilo-cliente.anterior.md`.
