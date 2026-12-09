# Plan de implementación: Motor básico de edición

**Rama**: `main` (directorio de la feature: `specs/001-motor-basico`) | **Fecha**: 2026-12-07 | **Spec**: [spec.md](spec.md)

**Entrada**: especificación de `specs/001-motor-basico/spec.md` y `docs/plan-consolidado.md`
(secciones 2–8, 18, 19 y 21), limitado a la feature 1 (sección 20).

## Resumen

El motor convierte un plan de edición JSON válido en un video final para Instagram (reel o
carrusel), TikTok o un tamaño personalizado, de punta a punta y con material sintético.

Partes del motor:

- **CLI**: un paquete Python, `editorvideo`, que se ejecuta con `python -m editorvideo <subcomando>`.
  Tiene siete subcomandos: `crear-proyecto`, `generar-prueba`, `analizar`, `validar`,
  `seleccionar`, `previsualizar` y `renderizar`.
- **Scripts del plugin**: dos scripts de solo biblioteca estándar, `verificar_entorno.py` e
  `instalar.py`.
- **Esqueleto del plugin**: uno que pase `claude plugin validate`.

Cómo funciona:

- **Validación**: Pydantic v2 comprueba el esquema; un paso adicional compara el plan contra los
  archivos reales.
- **Ejecución**: FFmpeg corre por `subprocess`, siempre con una lista de argumentos y nunca con
  shell.
- **Transcripción**: viene de un proveedor elegido por configuración, `simulado` o
  `whisper_local`. Si ninguno está disponible, el flujo sigue sin subtítulos y avisa.

Quedan fuera:

- Hyperframes
- Música y efectos
- Estilo y referencias
- URLs
- Memoria
- Skills y comandos del plugin

## Contexto técnico

**Lenguaje/versión**: Python ≥ 3.10.

**Dependencias principales**:

- Pydantic v2 y PyYAML para el motor.
- argparse, de la biblioteca estándar, para la CLI.
- FFmpeg y ffprobe del sistema, invocados por `subprocess`.
- Extra opcional `[local]`: faster-whisper.
- Los scripts `verificar_entorno.py` e `instalar.py` usan solo la biblioteca estándar.

**Almacenamiento**: archivos.

- JSON en `trabajo/` del proyecto del cliente.
- YAML de configuración en `config/` del plugin.
- Entorno virtual en `${CLAUDE_PLUGIN_DATA}`.

**Pruebas**: pytest.

- Marcador `lento` para la prueba de rendimiento.
- Material sintético generado con FFmpeg en `tmp_path`, dentro de una ruta con espacios y
  acentos.

**Plataforma objetivo**: Windows 10+ y macOS 12+ (cliente), y Linux (entorno de Cowork).

**Tipo de proyecto**: CLI y biblioteca empaquetadas dentro de un plugin de Claude.

**Metas de rendimiento**:

- Render final ≤ 2 min por minuto de video en el equipo de referencia (FR-031).
- Previsualización ≤ 1/3 del tiempo del render final del mismo plan (FR-020).

**Restricciones**:

- Lado corto de la previsualización ≤ 540 px.
- Tolerancias de duración: ±0,05 s en el análisis y ±0,1 s en previsualización y render.
- Tolerancia de corte de escena: ±0,2 s.
- Volumen: −14 LUFS ±1.
- Rutas con espacios y acentos.
- Escritura solo en el proyecto o en la carpeta de datos del plugin.
- Plugin < 200 MB y < 5.000 archivos.

**Escala/alcance**:

- Un usuario por equipo.
- Proyectos con unos pocos clips y videos finales de segundos a pocos minutos.

## Verificación de la constitución

*Puerta: debe pasar antes de la fase 0 y se revisa otra vez después de la fase 1.*

| Principio | Cómo lo cumple este plan | Estado |
|---|---|---|
| I. Qué vs. cómo | El plan JSON es la única entrada del render. Solo `ffmpeg.py` ejecuta FFmpeg; los demás módulos preparan los filtros y argumentos y se los pasan. | ✅ |
| II. Validar antes de ejecutar | `previsualizar` y `renderizar` llaman internamente a la misma validación que `validar` y se niegan si falla. Los errores nombran el campo y el clip. | ✅ |
| III. FFmpeg siempre funciona | Solo existe el renderizador FFmpeg. Si el transcriptor configurado no está instalado, se sigue sin transcripción ni subtítulos y se avisa. Esto resuelve el pendiente de la constitución sobre §8. | ✅ |
| IV. Multiplataforma | Todo con `pathlib`, `subprocess` con lista de argumentos y sin shell. El archivo `.ass` se pasa con ruta relativa y `cwd` (riesgo 4). Los fixtures usan `Mis Videos/Proyecto Ñandú`. | ✅ |
| V. Cowork y Claude Code | Sin `bin/`. Venv en `${CLAUDE_PLUGIN_DATA}`. No se empaquetan binarios ni modelos. `claude plugin validate` forma parte de las pruebas. | ✅ |
| VI. Secretos | La feature 1 no usa llaves de API: `whisper_openai` queda fuera. | ✅ |
| VII. Español | Módulos, funciones, CLI, `--help` y mensajes en español. Identificadores sin tildes ni ñ. | ✅ |
| VIII. Referencias de terceros | No aplica: las URLs quedan fuera de alcance. | N/A |
| IX. Ejemplos malos | No aplica: las carpetas `ejemplos/` solo se crean vacías. | N/A |
| X. Memoria | No aplica: fuera de alcance. | N/A |
| XI. Puntos de no retorno | `renderizar` exige una selección guardada. Un final existente solo se sobrescribe con `--sobrescribir`. | ✅ |
| XII. Probado antes de entregado | Cada criterio tiene una prueba pytest. El flujo completo va en una sola prueba de integración. No hay evals porque no hay skills. | ✅ |
| XIII. Simplicidad | Solo los módulos que usa la feature 1. `base.py` define solo `Transcriptor`, que tiene dos implementaciones. No hay interfaz `Renderizador` ni stubs de IA. Esto resuelve el pendiente de la constitución sobre §4. | ✅ |

**Resultado**: pasa, sin violaciones que justificar.

**Revisión tras la fase 1**: el diseño (data-model y contratos) mantiene el cumplimiento. El único
agregado al borrador de §6 es el campo `huella` del análisis, que exige FR-016.

## Estructura del proyecto

### Documentación (esta feature)

```text
specs/001-motor-basico/
├── plan.md              # este archivo
├── research.md          # fase 0
├── data-model.md        # fase 1
├── quickstart.md        # fase 1
├── contracts/           # fase 1: un contrato por subcomando y script
└── tasks.md             # fase 2 (/speckit-tasks)
```

### Código fuente (raíz del repositorio)

```text
.github/workflows/pruebas.yml             # integración continua: Windows, macOS y Linux (T068)

plugins/editor-videos/
├── .claude-plugin/plugin.json            # name: editor-videos
├── config/
│   ├── perfiles-exportacion.yaml         # instagram_reel, instagram_carrusel, tiktok, personalizado
│   ├── modelos.yaml                      # transcripcion: whisper_local | simulado
│   └── fuentes/                          # una fuente libre para subtítulos (ver research R6)
├── scripts/
│   ├── verificar_entorno.py              # SOLO biblioteca estándar
│   └── instalar.py                       # venv en ${CLAUDE_PLUGIN_DATA}; SOLO biblioteca estándar
├── motor/
│   ├── pyproject.toml                    # deps base: pydantic>=2, pyyaml; extra [local]: faster-whisper
│   └── editorvideo/
│       ├── __main__.py                   # argparse y subcomandos; errores esperables sin trazas
│       ├── errores.py                    # ErrorEsperable (mensaje en español, código 1)
│       ├── configuracion.py              # lee perfiles-exportacion.yaml, modelos.yaml, empresa.yaml (solo loudness)
│       ├── esquemas/
│       │   ├── analisis.py
│       │   ├── plan.py
│       │   ├── seleccion.py
│       │   └── perfiles.py
│       ├── proyecto.py                   # estructura de carpetas y rutas del proyecto
│       ├── ffmpeg.py                     # localizar y ejecutar ffmpeg/ffprobe; único lugar que arma comandos
│       ├── proveedores/
│       │   ├── base.py                   # Protocol Transcriptor (solo este)
│       │   ├── simulado.py
│       │   ├── whisper_local.py          # importa faster-whisper solo si está instalado
│       │   └── registro.py               # elige el transcriptor por modelos.yaml o --transcriptor
│       ├── analizar.py
│       ├── escenas.py                    # filtro scdet
│       ├── subtitulos.py                 # .ass por frase, mapeado a la línea de tiempo del plan
│       ├── perfiles.py                   # encuadre: recortar / rellenar; orientación
│       ├── validar.py
│       ├── seleccionar.py
│       ├── previsualizar.py
│       ├── renderizar.py                 # incluye la normalización a −14 LUFS
│       └── prueba.py                     # material sintético determinista
├── tests/
│   ├── conftest.py                       # proyecto de prueba en "Mis Videos/Proyecto Ñandú" (sesión)
│   ├── unitarias/                        # esquemas, validación, nombres, orientación
│   ├── contrato/                         # CLI: códigos de salida, --help en español, sin trazas
│   └── integracion/                      # analizar, previsualizar, renderizar, flujo completo, plugin
└── README.md
```

**Decisión de estructura**: se usa la estructura de §4 del plan consolidado, recortada a la
feature 1. Estos módulos de §4 **no se crean** ahora:

- `commands/`, `skills/` y `evals/` (feature 2)
- `limpieza.py`, `versiones.py` y `verificar_salida.py` (feature 2)
- `audio/` (feature 3)
- `extraer_estilo.py`, `referencias_url.py`, `temporal.py` y `revisar.py` (feature 4)
- `memoria.py` (feature 5)
- `rostro.py`, `render_hyperframes.py` y `componer_hyperframes.py` (feature 6)
- `imagen_ia.py` y `video_ia.py` (feature 8)
- `whisper_openai.py`, porque no lo exige ninguna historia
- `.claude-plugin/marketplace.json` en la raíz del repo, porque la HU9 no lo pide

Estos módulos **se agregan** respecto a §4:

- `errores.py` y `configuracion.py`, que la feature 1 usa.
- `seleccionar.py`: hace falta un modo determinista de crear `seleccion.json` hasta que la
  feature 2 lo haga desde el chat.

## Seguimiento de complejidad

No hay violaciones de la constitución que justificar.
