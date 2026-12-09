# Plan consolidado — Plugin `editor-videos` (v2.2)

> Documento de traspaso. Resume TODAS las decisiones de diseño.
> v1: 2026-12-02 (chat de planificación). v2: 2026-12-05 (mejoras tomadas de la
> comparación con la guía "Editor de video con IA" de Converzzo). v2.1: 2026-12-05
> (video modelo único, sección 13.1). v2.2: 2026-12-05 (solo dos motores de render).
> Cambios en la sección 22.
> Es el insumo técnico para `/speckit-plan`. Si algo aquí contradice la constitución,
> manda la constitución.

## 1. Qué es

Plugin para Claude (Cowork y Claude Code) que edita videos **ya grabados** a partir
de una solicitud en texto. Lo usa un cliente final desde la app de Claude, en su
propio computador (Windows o macOS).

Flujo:

```
material original + solicitud del cliente
  -> análisis (transcripción por palabra, escenas, silencios, tomas repetidas)
  -> hasta 4 preguntas de opción múltiple al cliente (con recomendación)
  -> 3 planes de edición (JSON)
  -> validación + revisión contra ejemplos malos
  -> 3 previsualizaciones
  -> el cliente elige uno por chat
  -> pregunta plataforma y formato
  -> render final + verificación de la salida
  -> correcciones por chat (v2, v3…) sin borrar versiones anteriores
```

## 2. Principio de arquitectura

**Separar "qué hacer" de "cómo hacerlo".**

- Claude (vía skills) produce un **PLAN DE EDICIÓN en JSON**.
- El plan se valida con **Pydantic** antes de cualquier render.
- Un **renderizador separado** (Python + FFmpeg, y proveedores opcionales) lo ejecuta
  siempre igual.
- El esquema del plan es el **contrato** entre la parte probabilística (Claude)
  y la determinista (Python). Es la especificación ejecutable del proyecto.
- Las correcciones del cliente ("baja la música") también se hacen editando el plan,
  nunca el video directamente.

## 3. Hechos de la documentación de plugins (verificados el 2026-12-02)

Fuentes: code.claude.com/docs/en/plugins, /plugins-reference y
claude.com/docs/plugins/platform-support.

- Manifiesto en `.claude-plugin/plugin.json`; solo `name` es obligatorio. Todo lo
  demás (skills/, commands/, etc.) va en la raíz del plugin, no dentro de `.claude-plugin/`.
- **Prohibido `bin/` en la raíz**: Cowork y claude.ai se niegan a instalar el plugin.
- `${CLAUDE_PLUGIN_ROOT}`: ruta del plugin instalado. Cambia con cada actualización:
  no escribir estado ahí.
- `${CLAUDE_PLUGIN_DATA}`: `~/.claude/plugins/data/<id>/`, persiste entre
  actualizaciones. Aquí van el venv de Python, modelos (Whisper, detección de rostro)
  y cachés globales.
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
├── .specify/  .claude/  specs/           # SDD (Spec Kit) — fuera del plugin
├── docs/                                 # documentos de diseño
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
    │   ├── perfiles-exportacion.yaml     # incluye zonas seguras de cada plataforma
    │   ├── modelos.yaml
    │   └── plantillas/                   # empresa.yaml, estilo-cliente.md, urls.yaml,
    │                                     # nota.md, catalogo.yaml, hyperframes/
    ├── scripts/
    │   ├── verificar_entorno.py          # SOLO biblioteca estándar
    │   └── instalar.py                   # venv en ${CLAUDE_PLUGIN_DATA}
    ├── motor/
    │   ├── pyproject.toml                # extras: [local] faster-whisper, [tempo] librosa,
    │   │                                 # [rostro] detección de rostro
    │   └── editorvideo/                  # CLI: python -m editorvideo <subcomando>
    │       ├── __main__.py
    │       ├── esquemas/                 # plan, analisis, estilo, graficos, catalogo,
    │       │                             # referencias, memoria, generados (futuro)
    │       ├── proyecto.py
    │       ├── ffmpeg.py                 # localizar/ejecutar ffmpeg y ffprobe, rutas Win/mac
    │       ├── proveedores/
    │       │   ├── base.py               # solo Transcriptor; las demás interfaces (Renderizador,
    │       │   │                         # GeneradorImagen, GeneradorVideo) se crean cuando una
    │       │   │                         # feature las use (principio XIII)
    │       │   ├── whisper_local.py      # faster-whisper, con tiempos por palabra
    │       │   ├── whisper_openai.py     # OPENAI_API_KEY desde entorno
    │       │   ├── simulado.py           # transcriptor falso para pruebas
    │       │   ├── render_ffmpeg.py
    │       │   ├── render_hyperframes.py
    │       │   ├── imagen_ia.py          # stub (NoImplementado)
    │       │   ├── video_ia.py           # stub (NoImplementado)
    │       │   └── registro.py           # lee modelos.yaml
    │       ├── analizar.py
    │       ├── escenas.py                # filtro scdet de FFmpeg
    │       ├── limpieza.py               # NUEVO: silencios, tomas repetidas, muletillas
    │       ├── rostro.py                 # NUEVO: posición de la cara por tramo (zonas seguras)
    │       ├── extraer_estilo.py
    │       ├── referencias_url.py        # cascada de URLs
    │       ├── temporal.py               # carpeta temporal con borrado garantizado
    │       ├── audio/catalogo.py  audio/tempo.py  audio/mezcla.py
    │       ├── subtitulos.py             # .ass por frase o por palabra (karaoke)
    │       ├── perfiles.py               # recortar / rellenar / personalizado
    │       ├── componer_hyperframes.py   # plan -> composición HTML desde plantillas
    │       ├── validar.py
    │       ├── revisar.py
    │       ├── previsualizar.py
    │       ├── renderizar.py
    │       ├── verificar_salida.py       # NUEVO: control de calidad del video exportado
    │       ├── versiones.py              # NUEVO: v1, v2, v3 de planes y entregas
    │       ├── memoria.py
    │       └── prueba.py                 # genera material de prueba
    ├── tests/
    ├── evals/                            # propiedades de skills y comandos
    └── README.md
```

## 5. Carpeta de trabajo del cliente (fuera del plugin)

```text
mi-espacio/
├── config/empresa.yaml                   # marca, tono, tipografía, colores, duración objetivo,
│                                         # loudness objetivo, referencias_url, (futuro) presupuesto_ia
├── audio/musica/  audio/efectos/  audio/catalogo.yaml
├── memoria/estilo-cliente.md  memoria/estilo-cliente.anterior.md
└── proyectos/<nombre>/
    ├── entrada/                          # NUNCA se modifica ni se borra
    │   ├── originales/
    │   ├── referencias/                  # archivos, <nombre>.nota.md, urls.yaml
    │   ├── ejemplos/buenos/  ejemplos/malos/
    │   └── solicitud.txt
    ├── trabajo/
    │   ├── analisis/                     # <clip>.json, <clip>.limpieza.json, <clip>.rostro.json
    │   ├── perfiles-estilo/  cache-urls/  temporal-urls/
    │   ├── planes/plan-a.v1.json plan-b.v1.json plan-c.v1.json  plan-a.v2.json…
    │   ├── revision/reglas.json
    │   ├── respuestas.json               # respuestas a las preguntas previas
    │   └── seleccion.json
    └── salida/
        ├── propuestas/
        └── final/                        # <proyecto>_<perfil>_plan-<id>_v<n>.mp4
                                          # + <mismo-nombre>.resumen.md
```

## 6. Modelos de datos (borrador para `data-model.md`)

### 6.1 Análisis por clip — `trabajo/analisis/<clip>.json`
- `archivo`, `duracion_s`, `fps`, `ancho`, `alto`, `tiene_audio`
- `volumen_medio_lufs`
- `transcripcion`: `{ proveedor, idioma, segmentos: [{inicio, fin, texto, palabras: [{inicio, fin, texto, confianza}]}] }`
  (los tiempos por palabra pasan a ser obligatorios cuando hay voz)
- `escenas`: `[{inicio, fin}]`
- `version_esquema`, `generado_en`

### 6.2 Limpieza sugerida — `trabajo/analisis/<clip>.limpieza.json` (NUEVO)
- `silencios`: `[{inicio, fin, duracion_s}]` (umbral y duración mínima configurables)
- `tomas_repetidas`: `[{tramos: [{inicio, fin, texto}], recomendada: índice, motivo}]`
  (por defecto se recomienda la última toma completa)
- `muletillas`: `[{inicio, fin, texto}]` (opcional, lista configurable: "eh", "este", "o sea"…)
- `tramos_utiles`: `[{inicio, fin}]` = clip menos silencios, tomas descartadas y muletillas
- El planificador usa `tramos_utiles` como punto de partida para `clips`.

### 6.3 Rostro por clip — `trabajo/analisis/<clip>.rostro.json` (NUEVO, feature 6)
- Muestreo cada N fotogramas: `[{t, caja: {x, y, ancho, alto}, confianza}]`
- `zona_cara_dominante` por tramo, usada para validar que textos y subtítulos no tapen la cara.

### 6.4 Plan de edición — `trabajo/planes/plan-<id>.v<n>.json`
- `version_esquema`, `id` (a|b|c), `version` (1, 2, 3…), `basado_en` (versión anterior o null),
  `titulo`, `enfoque` (1–2 frases), `justificacion`
- `referencia_modelo` (NUEVO v2.1): id del perfil del video modelo, o null
- `cercania_modelo` (NUEVO v2.1): `alta | media | baja` (solo si hay modelo)
- `duracion_objetivo_s`
- `gancho` (NUEVO): `{ texto_en_pantalla, desde: 0, hasta (≤ 2 s), frase_hablada? }`
  — el gancho debe entenderse sin sonido
- `clips`: `[{ archivo, desde, hasta, origen: sugerido|manual, nota? }]` en orden
- `subtitulos`: `{ activado, modo: frase|palabra, resaltar_palabra_actual, estilo: estatico|animado,
  posicion, tamano }`
- `musica`: `{ pista_id | null, volumen_db, ducking, alinear_al_beat }`
- `efectos`: `[{ efecto_id, en_s, volumen_db, motivo }]` (cada efecto con razón)
- `graficos`: `{ titulos: [{texto, desde, hasta, posicion}], textos_en_pantalla: [...],
  transiciones: [{entre: [i, i+1], tipo, duracion_s}], intro?, outro?, llamado_accion? }`
- `generados` (FUTURO, feature 8): `[{ tipo: imagen|video, prompt, proveedor, duracion_s?,
  costo_estimado, uso: broll|fondo|..., etiqueta_ia: true }]`
- `renderizador`: `ffmpeg | hyperframes` (predeterminado `ffmpeg`)
- `exportacion`: `null` hasta que el cliente elige (ver seleccion.json)

### 6.5 Selección — `trabajo/seleccion.json`
- `plan_id`, `plan_version`, `perfil` (`instagram_reel` | `instagram_carrusel` | `tiktok` |
  `personalizado`), `ancho?`, `alto?` (solo personalizado, pares), `modo_encuadre`
  (`recortar` | `rellenar`), `elegido_en`

### 6.6 Perfil de estilo — `trabajo/perfiles-estilo/<id>.json`
- `tipo`: `referencia | ejemplo_bueno | ejemplo_malo`
- `fuente`: `archivo | url | url-medida`
- `modelo` (NUEVO v2.1): `true` si el cliente eligió este video como **modelo** de la
  edición ("quiero editar como este video"). Ver 6.7 y 13.1.
- Medidos (vacíos si `fuente: url`): `cortes_por_minuto`, `duracion_media_plano_s`,
  `tempo_bpm`, `volumen_medio_lufs`, `paleta_hex` (NUEVO, de los fotogramas),
  `duracion_s`, `silencios_por_minuto` (NUEVO)
- Observados por Claude (marcados como `observado`, no `medido`) (NUEVO):
  `gancho_3s`, `subtitulos` (tipografía aproximada + alternativa gratuita, tamaño, posición,
  colores, resaltado, animación), `graficos`, `encuadre`, `tono_voz`, `estructura`,
  `llamado_accion`, `sonido`
- `fotogramas` (solo `archivo`; para URL se borran y se guarda `descripcion_visual` en texto)
- `transcripcion`, `nota: { me_gusta, quiero_usar, no_usar, motivo? }` (motivo obligatorio en malos)
- Para URL: `url`, `metadatos`, `nivel_alcanzado`, `descargado_y_borrado: { valor, fecha }`

### 6.7 Guía de estilo del cliente — `memoria/estilo-cliente.md` (ampliada)
Encabezado de versión (sin cambios) + secciones fijas (NUEVO):
1. Esencia (una frase + 3–5 palabras)
2. Paleta (hex y uso)
3. Tipografías (con alternativa gratuita)
4. Subtítulos
5. Ritmo y cortes
6. Gancho (fórmulas)
7. Gráficos y animaciones
8. Sonido
9. Estructura y llamado a la acción
10. Lo que NO hago

Regla de evidencia (actualizada en v2.1). Cada regla indica de dónde sale. Una regla
entra a la guía por una de estas tres vías:
1. **Se observó en al menos 2 referencias** (cuando el cliente aporta varias sin elegir una).
2. **El cliente la confirmó** explícitamente en el chat.
3. **Viene del video que el cliente eligió como modelo** (`modelo: true`). Basta ese único
   video, pero solo se promueve a la guía permanente si el cliente lo confirma al cerrar
   la sesión (ver 13.1 y 16).

Lo medido se distingue de lo observado.

```markdown
---
version: 3
fecha: 2026-12-05
estado: probada   # probada | sin probar
---
```

### 6.8 Catálogo de audio — `audio/catalogo.yaml`
Una entrada por pista: `id, archivo, tipo (musica|efecto), animo, bpm, duracion_s, licencia`.
Efectos con categoría (`whoosh`, `pop`, `impacto`, `riser`…) para sincronizarlos con
cortes y animaciones. Comando `catalogar` completa duración y BPM automáticamente.

## 7. Perfiles de exportación — `config/perfiles-exportacion.yaml`

| Plataforma | Formato | Resolución |
|---|---|---|
| instagram | reel | 1080x1920 |
| instagram | carrusel | 1080x1350 |
| tiktok | video | 1080x1920 |
| personalizado | — | ancho x alto (pares) |

Cada perfil incluye además (NUEVO) su **zona segura**: márgenes donde la plataforma
pone botones, descripción y nombre de usuario. Ningún texto ni subtítulo va ahí.

Modos de encuadre: `recortar` (centrado en la cara si hay datos de rostro; si no, centro)
y `rellenar` (fondo desenfocado). Salida final: H.264 + AAC, `yuv420p`, `+faststart`.
Loudness objetivo configurable (predeterminado −14 LUFS integrado), voz siempre por
encima de la música.

## 8. Proveedores — `config/modelos.yaml`

| Capacidad | Opciones | Predeterminado |
|---|---|---|
| transcripción | `whisper_local` (faster-whisper), `whisper_openai`, `simulado` | `whisper_local`, modelo `small`, CPU, tiempos por palabra |
| render | `ffmpeg`, `hyperframes` | `ffmpeg` |
| rostro | detección local (extra `[rostro]`) | desactivado hasta feature 6 |
| segmentación de persona | local (feature 7) | desactivado |
| imagen_ia | stub | desactivado |
| video_ia | stub | desactivado |

Llaves de API solo desde variables de entorno.
Si un proveedor opcional falla o no está instalado → caer a `ffmpeg` y avisar al cliente.
Sin transcriptor disponible (por ejemplo, falta el extra `[local]`), el flujo sigue sin
transcripción ni subtítulos y avisa al cliente en español (principio III); nunca se detiene.

## 9. Análisis y limpieza automática (NUEVO)

- **Silencios**: combinación de `silencedetect` de FFmpeg y huecos entre palabras de
  la transcripción. Parámetros en `empresa.yaml` (umbral dB, duración mínima, margen
  que se conserva antes/después de cada frase para que no suene cortado).
- **Tomas repetidas**: se comparan segmentos de la transcripción por similitud de texto;
  si dos o más tramos dicen casi lo mismo, se marcan como tomas y se recomienda la última
  completa.
- **Muletillas**: opcional, lista configurable.
- El resultado es una **sugerencia**: el planificador decide, y cada plan puede usar más
  o menos limpieza (p. ej. plan A ritmo rápido, plan C conserva pausas dramáticas).

## 10. Interacción con el cliente en `/editar` (ampliado)

1. Verificar entorno y preparar proyecto.
2. Analizar material (incluye limpieza sugerida).
3. **Preguntas previas** (NUEVO): máximo 4, de opción múltiple, con la opción recomendada
   marcada (objetivo, duración, llamado a la acción, efectos deseados/no deseados).
   Si hay video modelo, una de las preguntas confirma los rasgos dudosos y los conflictos
   con la guía o con ejemplos malos (13.1).
   Se guardan en `trabajo/respuestas.json`. Si el cliente no responde, se usan las
   recomendadas y se dice.
4. 3 planes → validar → revisar → previsualizar → el cliente elige.
5. Plataforma y formato → render final.
6. **Verificación de la salida** (NUEVO, sección 11).
7. Entrega con **resumen** (NUEVO): qué pasa en cada tramo, qué herramienta lo hizo y qué
   se puede ajustar fácilmente.
8. **Correcciones por chat** (NUEVO): "baja la música", "corta la pausa del segundo 12",
   "sube los subtítulos". Claude crea `plan-<id>.v<n+1>.json` basado en el anterior,
   valida, re-renderiza y entrega `..._v<n+1>.mp4`. Nunca se borra una versión anterior.

## 11. Verificación de la salida (NUEVO)

`editorvideo verificar-salida` comprueba sobre el archivo exportado:
- duración (±0,1 s del plan), resolución y códecs del perfil;
- loudness integrado (objetivo ±1 LUFS) y que la voz quede por encima de la música;
- sincronía de subtítulos (tiempos del `.ass` contra la transcripción);
- que ningún texto caiga en la zona segura de la plataforma ni (con datos de rostro)
  sobre la cara;
- que el gancho exista en los primeros 2 s.

Además, Claude revisa **fotogramas fijos en los momentos clave** (gancho, cada título,
llamado a la acción) antes de entregar y corrige lo que se vea mal.
Si una comprobación falla, no se entrega como final: se informa qué falló.

## 12. Audio

- Biblioteca local `audio/musica/` y `audio/efectos/` + catálogo YAML.
- Mezcla FFmpeg: ducking (`sidechaincompress`) de la música bajo la voz, efectos en los
  tiempos del plan, normalización (`loudnorm`).
- Efectos sutiles sincronizados con cortes, títulos y animaciones (cada uno con motivo
  en el plan); nada aparece "de golpe" sin intención.
- Tempo con librosa (dependencia **opcional**).
- No se genera música por IA en esta fase.

## 13. Referencias y ejemplos

- Cada video en `referencias/` y `ejemplos/` puede tener `<nombre>.nota.md`
  (`me_gusta`, `quiero_usar`, `no_usar`; en `malos` además `motivo`).
- `extraer-estilo` produce un perfil por video con las dimensiones de 6.6.
- Si las referencias tienen estilos muy distintos entre sí, se avisa al cliente y se le
  pregunta cuál priorizar (NUEVO).
- De referencias de otros creadores se extrae el lenguaje visual, nunca sus frases,
  contenido ni marcas (NUEVO, explícito).
- Ejemplos malos → reglas explícitas en `trabajo/revision/reglas.json`:
  - medibles (p. ej. "cortes por minuto > X") → las comprueba `revisar.py`
  - cualitativas (p. ej. "sin transiciones de barrido") → las revisa Claude en el skill
- Nunca se pasa un ejemplo malo al planificador como modelo a imitar.

### 13.1 Video modelo: "quiero mi edición como este video" (NUEVO v2.1)

El cliente puede elegir **un solo video** como modelo de la edición. Con eso basta; no se
exige la regla de 2 videos.

**Cómo se marca** (cualquiera de las tres formas):
- Lo dice en el chat o en `solicitud.txt` ("hazlo como este video", "usa este de modelo").
  Claude confirma cuál es y lo marca.
- En la nota del archivo: `modelo: sí` en `<nombre>.nota.md`.
- En `referencias/urls.yaml`: `modelo: true` en la entrada de la URL.

Solo puede haber **un modelo por proyecto**. Si el cliente marca otro, Claude pregunta
si reemplaza al anterior.

**Qué se extrae del modelo:** todas las dimensiones de 6.6 (ritmo, cortes por minuto,
duración de plano, gancho, subtítulos, paleta, gráficos, transiciones, sonido, encuadre,
estructura, llamado a la acción), con el máximo detalle posible.

**Estilo vs. casualidad:** con un solo video no se puede comparar para saber qué es estilo
y qué es propio de ese contenido (un chiste, un producto, una transición única). Claude
separa los rasgos en:
- **de estilo** (se aplican): ritmo, tipografía, colores, forma del gancho, mezcla de audio…
- **del contenido** (no se copian): frases, temas, marcas, personas, datos.
- **dudosos**: se incluyen en las preguntas previas de `/editar` ("¿El zoom del segundo 8
  también lo quieres en tu video?").

**Prioridad cuando hay conflicto** (de mayor a menor) para ESE proyecto:
1. Lo que el cliente pide en el chat o en `solicitud.txt`.
2. Reglas de ejemplos malos y la sección "Lo que NO hago" de la guía: si el modelo las
   contradice, **no se aplica en silencio**; Claude avisa y pregunta qué prefiere.
3. El video modelo.
4. La guía de estilo vigente (`estilo-cliente.md`).
5. Las demás referencias.

**Fidelidad según la fuente:**
- `fuente: archivo` o `url-medida` → modelo completo (medido + observado).
- `fuente: url` (no se pudo descargar) → solo cualitativo. Claude avisa que la imitación
  será aproximada y sugiere subir el archivo.

**En los planes:** al haber modelo, los 3 planes lo siguen, pero con distinta cercanía
(p. ej. plan A muy fiel, plan B fiel con el ritmo de la guía del cliente, plan C solo
toma el gancho y los subtítulos). Cada plan registra `referencia_modelo` y
`cercania_modelo: alta | media | baja`.

**Efecto en la memoria:** el modelo vale para el proyecto. En `/cerrar-sesion`, si el
video final funcionó, Claude propone qué rasgos del modelo pasar a la guía permanente,
con el antes/después habitual.

## 14. Referencias por URL

Objetivo: **obtener la máxima información de cada URL** (siempre de terceros; el
contenido del cliente llega como archivo). Cascada; cada paso que falla se salta sin error:

1. **Caché** (`trabajo/cache-urls/`, `cache_dias` configurable).
2. **Metadatos sin descarga**: yt-dlp `--dump-json --skip-download`.
3. **Subtítulos** oficiales/automáticos en texto, sin descargar el video.
4. **Página**: Claude lee el texto visible; en webs normales (no plataformas de video)
   captura del aspecto visual vía Hyperframes.
5. **Descarga temporal para medir** (si `descarga_temporal: true`):
   - ≤ 480p a `trabajo/temporal-urls/<hash>/`
   - análisis completo (cortes/min, duración de plano, tempo, volumen, paleta, transcripción,
     fotogramas)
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

## 15. Renderizadores opcionales

**Decisión (v2.2): el proyecto tiene solo dos motores de render, FFmpeg (base y respaldo)
y Hyperframes (gráficos y animación).** No se agregan más motores sin revisar esta decisión.

### 15.1 Hyperframes (feature 6)
Framework de HeyGen (Apache 2.0) que convierte HTML/CSS/animaciones en MP4 deterministas
vía Chrome sin interfaz + FFmpeg. Requiere **Node.js ≥ 22.19** y FFmpeg.

- Proveedor `render: hyperframes`, opcional. FFmpeg siempre como respaldo.
- **Render híbrido**: FFmpeg corta clips (`desde/hasta`) y mezcla audio →
  `componer_hyperframes.py` arma la composición desde plantillas con clips + capas gráficas →
  `npx hyperframes render` → FFmpeg une audio y aplica el perfil.
- Subtítulos animados por palabra, títulos, llamados a la acción, transiciones.
- Previews con FFmpeg; tramos con gráficos animados se previsualizan en Hyperframes.
- Llamada por CLI (`npx hyperframes`), sin depender de su plugin.
- `hyperframes cloud render` **desactivado** (enviaría material del cliente a un tercero).

**Pendiente de verificar con una prueba técnica (tarea 0 de la feature 6):**
1. ¿Existe atributo de recorte/desplazamiento de la fuente en `<video>`? (no documentado)
2. ¿La CLI funciona en Windows y macOS?
3. ¿Puede exportar con canal alfa? (si sí: capas encima con FFmpeg, más rápido)
4. Flags de resolución/fps/calidad y tiempo de render por minuto de video.
5. Confirmar qué skills publica hoy el repositorio (p. ej. si existe "Embedded Captions").

### 15.2 Segmentación de persona (feature 7, NUEVO)
Recortar a la persona del fondo para texto o gráficos detrás de ella, fondo verde,
efectos tipo recorte de papel. Modelo local, opcional, pesado → extra aparte.

## 16. Memoria entre sesiones

- `memoria/estilo-cliente.md` (vigente) y `memoria/estilo-cliente.anterior.md`
  (última versión que funcionó). Sin historial de sesiones.
- `/cerrar-sesion`:
  1. Resumen en chat (tema iterado, qué gustó, lo más importante). No se guarda.
  2. Pregunta si el video final funcionó → si sí, vigente pasa a `probada`.
  3. Propone cambios a la guía con antes/después y pide confirmación.
     Las correcciones repetidas en el chat durante la sesión ("sube los subtítulos" dos
     veces) son buenas candidatas a regla (NUEVO). Si hubo video modelo y el resultado
     funcionó, se proponen sus rasgos de estilo como reglas nuevas (NUEVO v2.1).
  4. Al confirmar: si vigente es `probada` → copiar a `.anterior.md` (sobrescribe) y escribir
     la nueva como `sin probar`. Si vigente es `sin probar` → NO tocar la anterior; solo
     reemplazar vigente.
  5. Guía corta: fusionar reglas repetidas, eliminar obsoletas, respetar las 10 secciones.
- `/revertir-estilo`: intercambia vigente y anterior con confirmación; si no hay anterior,
  informa y no hace nada.
- `planificar-edicion` lee siempre `estilo-cliente.md`, nunca la anterior (salvo al revertir).
- Toda la lógica de versión/estado en `memoria.py` (determinista).

## 17. Generación con IA (FASE FUTURA, feature 8, NUEVO detalle)

Los stubs `imagen_ia` y `video_ia` ya existen; cuando se implementen:
- Lo generado entra al plan en `generados` con prompt, proveedor y **costo estimado**.
- `config/empresa.yaml` define `presupuesto_ia` por video y por mes; `validar` rechaza un plan
  que lo supere.
- El costo se muestra en cada una de las 3 propuestas; nada se genera sin aprobación del
  cliente en el chat.
- Caché por prompt + proveedor para no pagar dos veces lo mismo.
- Todo lo generado se marca `etiqueta_ia: true` para poder declararlo en las plataformas
  que lo exigen.
- Proveedores intercambiables detrás de la interfaz de `proveedores/base.py`.
- Candidato a nuevo principio de la constitución en esa feature: "ningún recurso de pago se
  usa sin costo estimado y aprobación explícita".

## 18. Verificación de entorno

`scripts/verificar_entorno.py` (solo stdlib): Python ≥ 3.10, ffmpeg/ffprobe en PATH,
venv instalado, paquetes, yt-dlp actualizado, Node ≥ 22.19 y Chrome (solo si se usa
Hyperframes, con render de prueba de 2 s), extras opcionales instalados. Explica
cómo instalar lo que falte en Windows (winget), macOS (Homebrew) y Linux (Cowork).
Nunca instala nada sin que el cliente lo confirme.

## 19. Riesgos conocidos

1. Entorno de ejecución de Cowork puede no ser el SO del cliente → probar allí.
2. librosa pesada (numba) en Windows → opcional.
3. faster-whisper descarga el modelo en el primer uso → a `${CLAUDE_PLUGIN_DATA}`.
4. Filtro `subtitles` de FFmpeg y rutas de Windows → `.ass` en ruta relativa y `cwd`.
5. Rutas con espacios y acentos → caso de prueba obligatorio.
6. El video de prueba sintético no tiene voz → transcriptor `simulado` en pruebas; la
   limpieza (silencios, tomas repetidas) se prueba con transcripciones simuladas que
   incluyen repeticiones y pausas conocidas.
7. yt-dlp se rompe cuando las plataformas cambian → actualizar seguido.
8. (NUEVO) Detección de tomas repetidas por similitud de texto puede fallar si la persona
   reformula mucho → es solo sugerencia; el plan y el cliente deciden.
9. (NUEVO) Modelos de rostro/segmentación agregan peso e instalación → extras opcionales.

## 20. Hoja de ruta por features (una spec por feature)

| # | Feature | Entrega verificable |
|---|---|---|
| 1 | Motor básico | Verificar entorno, proyecto, material de prueba, analizar, validar plan, previsualizar y renderizar con FFmpeg y perfiles. Esqueleto del plugin que pasa `claude plugin validate`. **Sin cambios respecto a v1** (solo: el nombre final con versión `_v<n>` puede resolverse en `/speckit-clarify`). |
| 2 | Planificación y `/editar` | Skills; **limpieza automática** (silencios, tomas repetidas); **preguntas previas**; 3 planes válidos y distintos con **gancho**; **subtítulos por palabra** (estáticos, FFmpeg); selección; plataforma/formato; **verificación de la salida**; **resumen de entrega**; **correcciones por chat con versiones**. Evals del plugin. |
| 3 | Audio | Catálogo con categorías de efectos, `catalogar`, ducking, efectos sincronizados con motivo, normalización, tempo opcional. |
| 4 | Estilo y referencias | `extraer-estilo` con dimensiones ampliadas (paleta hex, gancho, tipografía…), regla de ≥2 videos, aviso de estilos contradictorios, notas `.nota.md`, ejemplos buenos/malos, reglas, revisor, cascada de URLs. |
| 5 | Memoria | `/cerrar-sesion` (incluye proponer reglas a partir de correcciones repetidas), `/revertir-estilo`, guía con 10 secciones. |
| 6 | Hyperframes y zonas seguras | Prueba técnica (tarea 0), `graficos`, proveedor `render_hyperframes`, subtítulos animados por palabra, **detección de rostro**, **zonas seguras de plataforma y de cara**, respaldo a FFmpeg. |
| 7 | Efectos avanzados (NUEVO) | Segmentación de persona (texto o gráficos detrás de la persona, fondo verde). |
| 8 | IA generativa (futuro) | `generados`, presupuesto, costo por propuesta, caché, etiqueta IA. |

## 21. Cómo se prueba cada tipo de pieza

- **Motor Python (determinista):** cada criterio de aceptación → prueba pytest.
- **Skills y comandos (no deterministas):** propiedades que deben cumplirse siempre,
  medidas con evals del plugin (`evals/`) ejecutando varias veces. Ejemplos:
  - los 3 planes pasan `validar` y son distintos entre sí;
  - ninguno viola reglas de ejemplos malos;
  - todos tienen gancho en los primeros 2 s;
  - `/editar` hace como máximo 4 preguntas y pregunta la plataforma antes de renderizar;
  - una corrección por chat crea una versión nueva y no borra la anterior;
  - `planificar` nunca lee `estilo-cliente.anterior.md`;
  - con video modelo, los 3 planes lo referencian con cercanías distintas y ninguno copia
    frases, marcas ni datos del modelo;
  - si el modelo contradice una regla de ejemplos malos o "Lo que NO hago", Claude pregunta
    en lugar de aplicarlo;
  - nunca se modifica nada en `entrada/`.

## 22. Cambios de v2 respecto a v1

Tomados de la comparación con la guía de Converzzo (skills de terceros + prompt maestro),
conservando la arquitectura de plan JSON validado:

| Mejora | Dónde | Feature |
|---|---|---|
| Corte automático de silencios, tomas repetidas y muletillas | `limpieza.py`, 6.2, 9 | 2 |
| Hasta 4 preguntas previas de opción múltiple con recomendación | 10 | 2 |
| Gancho obligatorio en los primeros 2 s, legible sin sonido | 6.4, 11 | 2 |
| Subtítulos por palabra con palabra actual resaltada | 6.1, 6.4, `subtitulos.py` | 2 (estático), 6 (animado) |
| Verificación de la salida + revisión de fotogramas clave | `verificar_salida.py`, 11 | 2 |
| Resumen de entrega por tramo | 10 | 2 |
| Correcciones por chat con versiones v1, v2… sin borrar | `versiones.py`, 6.4, 10 | 2 |
| Efectos de sonido con motivo y categoría | 6.4, 6.8, 12 | 3 |
| Perfil de estilo ampliado (paleta hex, gancho, tipografía + alternativa, etc.) | 6.6 | 4 |
| Regla de evidencia: ≥2 videos, confirmación del cliente o video modelo; medido vs observado | 6.7 | 4 |
| **(v2.1)** Video modelo único: marcado, estilo vs. contenido, prioridades, cercanía por plan | 6.4, 6.6, 10, 13.1, 16, 21 | 4 (perfil y planes), 2 (pregunta en `/editar`), 5 (promoción a la guía) |
| Aviso de referencias contradictorias; no copiar frases ni marcas | 13 | 4 |
| Guía de estilo con 10 secciones fijas; reglas a partir de correcciones repetidas | 6.7, 16 | 5 |
| "Nunca tapar la cara" + zonas seguras de plataforma | `rostro.py`, 6.3, 7, 11 | 6 |
| Segmentación de persona (texto detrás) | 15.2 | 7 |
| **(v2.2)** Solo dos motores de render: FFmpeg y Hyperframes (Remotion descartado por ahora) | 15 | — |
| IA generativa con costo, presupuesto, caché y etiqueta | 17 | 8 |
| `entrada/` nunca se modifica (explícito) | 5, 21 | todas |