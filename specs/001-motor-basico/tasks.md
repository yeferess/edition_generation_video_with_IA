---

description: "Lista de tareas de la feature 1: motor básico de edición"
---

# Tareas: Motor básico de edición

**Entrada**: documentos de diseño de `specs/001-motor-basico/`

**Prerrequisitos**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Pruebas**: las pidió el usuario y las exige la constitución (principio XII). En cada fase,
las pruebas se escriben **primero** y deben **fallar** antes de implementar.

**Organización**: las tareas se agrupan por historia de usuario.

- La etiqueta `[USn]` corresponde a la `HUn` de spec.md; se conserva la numeración de la spec.
- Las fases van en orden de prioridad: P1 (US3, US4, US6, US8) → P2 (US1, US5, US7, US9) → P3 (US2).

## Formato: `[ID] [P?] [Historia] Descripción`

- **[P]**: se puede hacer en paralelo (archivos distintos y sin dependencias pendientes).
- **[USn]**: historia de usuario a la que pertenece la tarea.

## Convenciones de rutas

- Todas las rutas son relativas a la raíz del repositorio. El plugin vive en
  `plugins/editor-videos/`.
- **Paquete**: `plugins/editor-videos/motor/editorvideo/`.
- **Pruebas**: `plugins/editor-videos/tests/{unitarias,contrato,integracion}/`.
- Las referencias del tipo `data-model.md PlanEdicion.id` remiten a la definición canónica del
  campo. No se repiten sus restricciones aquí.

---

## Fase 1: Preparación (infraestructura compartida)

**Propósito**: estructura del repositorio, empaquetado y herramientas de prueba.

- [X] T001 Crear la estructura de carpetas de plan.md, «Código fuente»:
  - `plugins/editor-videos/.claude-plugin/`
  - `plugins/editor-videos/config/fuentes/`
  - `plugins/editor-videos/scripts/`
  - `plugins/editor-videos/motor/editorvideo/esquemas/` y `plugins/editor-videos/motor/editorvideo/proveedores/`, cada una con su `__init__.py`
  - `plugins/editor-videos/tests/unitarias/`, `plugins/editor-videos/tests/contrato/` y `plugins/editor-videos/tests/integracion/`
- [X] T002 Crear `plugins/editor-videos/motor/pyproject.toml`:
  - paquete `editorvideo`, `requires-python >=3.10`;
  - dependencias base `pydantic>=2,<3` y `pyyaml>=6`;
  - extra `local = ["faster-whisper"]` y extra `dev = ["pytest"]`.
- [X] T003 [P] Crear `plugins/editor-videos/tests/pytest.ini`:
  - marcador `lento` (rendimiento, equipo de referencia);
  - marcador `red` (necesita internet);
  - por defecto, `-m "not lento"`.
- [X] T004 [P] Crear o actualizar `.gitignore` en la raíz del repositorio con `.datos-plugin/`, `__pycache__/`, `.pytest_cache/` y `*.egg-info/`.
- [X] T005 [P] Agregar a `plugins/editor-videos/config/fuentes/` una fuente libre sin serifa en negrita, con licencia OFL y menos de 200 KB (p. ej. `Roboto-Bold.ttf`), junto con su archivo de licencia (research R6).

---

## Fase 2: Base (prerrequisitos que bloquean todas las historias)

**Propósito**: errores, FFmpeg, configuración, esquemas, rutas del proyecto y esqueleto de la CLI.

**⚠️ CRÍTICO**: ninguna historia puede empezar hasta terminar esta fase.

### Pruebas de la base (escribir primero; deben fallar)

- [X] T006 [P] Crear `plugins/editor-videos/tests/conftest.py`.
  - Agrega `plugins/editor-videos/motor` a `sys.path`.
  - Fixture `raiz_acentos`: `tmp_path_factory / "Mis Videos" / "Proyecto Ñandú"`.
  - Fixture `ejecutar_cli(*args, env=None)`: ejecuta `sys.executable -m editorvideo`.
    - Usa `PYTHONPATH=motor`, `PYTHONUTF8=1` y `PYTHONIOENCODING=utf-8`.
    - Devuelve `CompletedProcess`.
  - Utilidad `sondear(ruta)`: ffprobe en JSON.
  - Marca `requiere_ffmpeg`, que salta la prueba si ffmpeg no está en el `PATH`.
- [X] T007 [P] Escribir `plugins/editor-videos/tests/contrato/test_cli_base.py`.
  - `python -m editorvideo --help` está en español: contiene `uso:` y no contiene `usage:` ni `show this help message` (RNF-001).
  - Un `ErrorEsperable` produce `Error: …` en stderr y código 1.
  - Una excepción inesperada produce un mensaje genérico en español, escribe el detalle en `trabajo/registro.txt` y no muestra `Traceback` (research R2).
- [X] T008 [P] Escribir `plugins/editor-videos/tests/unitarias/test_esquemas.py`.
  - Casos válidos e inválidos de cada campo restringido de data-model.md §1–§5.
  - Debe rechazar un campo desconocido (`extra="forbid"`).
  - Prueba la traducción de errores de Pydantic a líneas en español con el formato `clips[0].hasta (clip «x.mp4»): …`.
- [X] T009 [P] Escribir `plugins/editor-videos/tests/unitarias/test_ffmpeg.py`.
  - Con un `PATH` vacío, localizar ffmpeg lanza `ErrorEsperable` con un mensaje en español.
  - `ejecutar` usa una lista de argumentos, sin shell, y admite `cwd`.
  - `sondear` devuelve duración, dimensiones, fps y si hay audio de un clip `lavfi` de 1 s generado en `raiz_acentos`.
- [X] T010 [P] Escribir `plugins/editor-videos/tests/unitarias/test_configuracion.py`.
  - Los 4 perfiles tienen sus dimensiones.
  - `modelos.yaml` usa `whisper_local` por defecto.
  - `loudness_objetivo_lufs` vale −14 si no hay `empresa.yaml`; si existe `<espacio>/config/empresa.yaml`, se usa su valor.
- [X] T011 [P] Escribir `plugins/editor-videos/tests/unitarias/test_proyecto.py`.
  - Rutas de `Proyecto`: entrada, originales, análisis, planes, temporal, propuestas, final, `seleccion.json` y registro.
  - Resolución de `PLAN`: un nombre dentro de `trabajo/planes/` o una ruta.
  - `espacio` es igual a `proyecto.parents[1]`.
  - Todo funciona con espacios y acentos.

### Implementación de la base

- [X] T012 [P] Implementar `plugins/editor-videos/motor/editorvideo/errores.py` (research R2):
  - `ErrorEsperable(mensaje)`;
  - `traducir_errores_pydantic(error, documento)`, que nombra el campo y, si existe, el clip.
- [X] T013 [P] Implementar `plugins/editor-videos/motor/editorvideo/ffmpeg.py`, el único módulo que llama a `subprocess` (principio I).
  - Localiza `ffmpeg` y `ffprobe` con `shutil.which`.
  - `ejecutar(argumentos, cwd=None)` usa una lista de argumentos, sin shell, y devuelve stderr.
  - `sondear(ruta)` devuelve un dict con `duracion_s`, `ancho`, `alto`, `fps` y `tiene_audio` (research R4).
  - Los errores se lanzan como `ErrorEsperable` en español.
- [X] T014 [P] Crear `plugins/editor-videos/config/perfiles-exportacion.yaml` con los valores de data-model.md §4:
  - `PerfilExportacion.ancho`, `PerfilExportacion.alto` y `PerfilExportacion.fps`;
  - `PerfilExportacion.codec_video`, `PerfilExportacion.pix_fmt`, `PerfilExportacion.codec_audio`, `PerfilExportacion.audio_kbps`, `PerfilExportacion.audio_hz` y `PerfilExportacion.faststart`.
- [X] T015 [P] Crear `plugins/editor-videos/config/modelos.yaml` con data-model.md §5:
  - `ConfiguracionModelos.transcripcion.proveedor`, `ConfiguracionModelos.transcripcion.modelo`, `ConfiguracionModelos.transcripcion.dispositivo` y `ConfiguracionModelos.transcripcion.idioma`.
- [X] T016 [P] Implementar `plugins/editor-videos/motor/editorvideo/esquemas/perfiles.py`: modelo Pydantic de los campos de data-model.md §4.
  - `PerfilExportacion.ancho`, `PerfilExportacion.alto`, `PerfilExportacion.fps`, `PerfilExportacion.codec_video`, `PerfilExportacion.pix_fmt`, `PerfilExportacion.codec_audio`, `PerfilExportacion.audio_kbps`, `PerfilExportacion.audio_hz` y `PerfilExportacion.faststart`.
  - En `personalizado`, ancho y alto son nulos.
- [X] T017 [P] Implementar `plugins/editor-videos/motor/editorvideo/esquemas/analisis.py` con `extra="forbid"`, según data-model.md §1:
  - `AnalisisClip.version_esquema`, `AnalisisClip.archivo`, `AnalisisClip.duracion_s`, `AnalisisClip.fps`, `AnalisisClip.ancho`, `AnalisisClip.alto`, `AnalisisClip.tiene_audio`, `AnalisisClip.transcripcion`, `AnalisisClip.escenas`, `AnalisisClip.aviso`, `AnalisisClip.huella` y `AnalisisClip.generado_en`;
  - `Transcripcion.proveedor`, `Transcripcion.idioma` y `Transcripcion.segmentos`;
  - `Segmento.inicio`, `Segmento.fin`, `Segmento.texto` y `Segmento.palabras`;
  - `Palabra.inicio`, `Palabra.fin`, `Palabra.texto` y `Palabra.confianza`;
  - `Escena.inicio` y `Escena.fin`;
  - `Huella.tamano_bytes` y `Huella.modificado_ns`.
- [X] T018 [P] Implementar `plugins/editor-videos/motor/editorvideo/esquemas/plan.py` con `extra="forbid"`, según data-model.md §2:
  - `PlanEdicion.version_esquema`, `PlanEdicion.id`, `PlanEdicion.version`, `PlanEdicion.basado_en`, `PlanEdicion.titulo`, `PlanEdicion.enfoque`, `PlanEdicion.justificacion`, `PlanEdicion.duracion_objetivo_s`, `PlanEdicion.clips`, `PlanEdicion.subtitulos` y `PlanEdicion.renderizador`;
  - `TramoClip.archivo`, `TramoClip.desde`, `TramoClip.hasta`, `TramoClip.origen` y `TramoClip.nota`;
  - `Subtitulos.activado` y `Subtitulos.modo`.
  - Aquí van solo las reglas de esquema. `hasta > desde` y las comprobaciones contra archivos reales van en `validar.py`.
- [X] T019 [P] Implementar `plugins/editor-videos/motor/editorvideo/esquemas/seleccion.py` con `extra="forbid"`, según data-model.md §3:
  - `Seleccion.version_esquema`, `Seleccion.plan_id`, `Seleccion.plan_version`, `Seleccion.perfil`, `Seleccion.ancho`, `Seleccion.alto`, `Seleccion.modo_encuadre` y `Seleccion.elegido_en`.
- [X] T020 Implementar `plugins/editor-videos/motor/editorvideo/configuracion.py` (depende de T014–T016).
  - Ruta del plugin: `Path(__file__).parents[2]`.
  - Carga los perfiles como `PerfilExportacion` y lee `modelos.yaml`.
  - `loudness_objetivo(espacio)` lee la configuración de la empresa de data-model.md §6. Su único campo es `loudness_objetivo_lufs` y vale −14 por defecto.
- [X] T021 Implementar `plugins/editor-videos/motor/editorvideo/proyecto.py`: clase `Proyecto` con sus rutas, `resolver_plan(arg)` y `espacio`. Aún no crea carpetas: eso llega en US3.
- [X] T022 Implementar `plugins/editor-videos/motor/editorvideo/__main__.py` (research R1 y R2; depende de T012).
  - argparse con todos los textos en español: `uso:`, `argumentos posicionales`, `opciones` y `muestra esta ayuda y termina`.
  - Registro de subcomandos que cada historia amplía.
  - Manejo de errores: `ErrorEsperable` produce stderr `Error: …` y código 1.
  - Una excepción inesperada escribe en `trabajo/registro.txt`, muestra un mensaje genérico en español y sale con 1.
  - Un error de uso sale con 2.

**Punto de control**: T007–T011 pasan y la base está lista.

---

## Fase 3: Historia de usuario 3 - Crear un proyecto (Prioridad: P1) 🎯 MVP

**Objetivo**: crear una carpeta de proyecto ordenada sin borrar nada de lo que ya existe.

**Prueba independiente**: crear un proyecto en `Mis Videos/Proyecto Ñandú`, comprobar la estructura y repetir con archivos dentro.

### Pruebas de la US3 (escribir primero; deben fallar)

- [X] T023 [P] [US3] Escribir `plugins/editor-videos/tests/contrato/test_crear_proyecto.py` según contracts/crear-proyecto.md:
  - la estructura completa existe;
  - si se repite con archivos en `entrada/originales/` y un `solicitud.txt` con contenido, los hashes quedan intactos;
  - si la ruta es un archivo, da error y código 1;
  - `--help` está en español;
  - la ruta tiene espacios y acentos.

### Implementación de la US3

- [X] T024 [US3] Agregar `Proyecto.crear()` en `plugins/editor-videos/motor/editorvideo/proyecto.py`:
  - `mkdir(parents=True, exist_ok=True)`;
  - `solicitud.txt` solo se crea si no existe;
  - nunca sobrescribe.
- [X] T025 [US3] Registrar el subcomando `crear-proyecto` en `plugins/editor-videos/motor/editorvideo/__main__.py`, con los mensajes de contracts/crear-proyecto.md.

**Punto de control**: la US3 funciona y pasa sus pruebas.

---

## Fase 4: Historia de usuario 4 - Material de prueba (Prioridad: P1)

**Objetivo**: generar un proyecto sintético, determinista, con un plan válido.

**Prueba independiente**: generar dos veces y comparar el SHA-256; el plan de ejemplo pasa el esquema.

### Pruebas de la US4 (escribir primero; deben fallar)

- [X] T026 [P] [US4] Escribir `plugins/editor-videos/tests/contrato/test_generar_prueba.py` según contracts/generar-prueba.md:
  - existen `escena.mp4` (7 s, 1280x720, con audio), `vertical.mp4` (5 s, 720x1280, con audio) y `mudo.mp4` (3 s, sin flujo de audio);
  - existe `solicitud.txt`;
  - `trabajo/planes/plan-a.v1.json` se carga como `PlanEdicion`;
  - generar en dos carpetas distintas da el mismo SHA-256 en cada archivo;
  - con un `escena.mp4` ajeno ya presente y sin `--sobrescribir`, da código 1 y el hash del archivo ajeno no cambia;
  - con `--sobrescribir`, se regenera el material y un archivo que no es de prueba (`entrada/originales/mio.mp4`) queda intacto;
  - sin ffmpeg, da error en español y código 1.

### Implementación de la US4

- [X] T027 [US4] Implementar `plugins/editor-videos/motor/editorvideo/prueba.py` según research R10 y contracts/generar-prueba.md:
  - banderas `bitexact`, `-threads 1` y `-map_metadata -1`;
  - corte de escena en 4,0 s;
  - plan `plan-a.v1.json` con los tramos `escena.mp4` 1–6 s, `vertical.mp4` 0–3 s y `mudo.mp4` 0–2 s, con subtítulos activados;
  - antes de escribir, comprobar que no exista ninguno de los archivos de prueba; si existe alguno y no se pidió sobrescribir, lanzar `ErrorEsperable` sin escribir nada.
- [X] T028 [US4] Registrar el subcomando `generar-prueba` con `--sobrescribir` en `plugins/editor-videos/motor/editorvideo/__main__.py`.
- [X] T029 [US4] Agregar a `plugins/editor-videos/tests/conftest.py` el fixture de sesión `proyecto_prueba`.
  - Ejecuta `generar-prueba` en `raiz_acentos` una sola vez.
  - Las historias siguientes lo copian a `tmp_path` cuando necesitan modificarlo.

**Punto de control**: hay material sintético disponible para todas las pruebas siguientes.

---

## Fase 5: Historia de usuario 6 - Validar un plan (Prioridad: P1)

**Objetivo**: rechazar planes imposibles antes de renderizar, con mensajes que nombran el campo y el clip.

**Prueba independiente**: validar el plan de ejemplo y una variante inválida por cada regla.

### Pruebas de la US6 (escribir primero; deben fallar)

- [X] T030 [P] [US6] Escribir `plugins/editor-videos/tests/unitarias/test_validar.py`, con un plan mutado por cada regla de data-model.md §2 y §3:
  - el clip no existe;
  - `hasta <= desde`;
  - `hasta` supera la duración;
  - el perfil no existe;
  - `personalizado` con ancho o alto impar o ≤ 0.

  Además, comprobar que:
  - se informan todos los errores, no solo el primero;
  - el hash del plan no cambia (FR-019);
  - `escena.mp4` en `instagram_reel` da un aviso de orientación y código 0 (clarificación 1).
- [X] T031 [P] [US6] Escribir `plugins/editor-videos/tests/contrato/test_validar_cli.py` según contracts/validar.md: códigos 0 y 1, modo `--seleccion`, JSON mal formado, campo desconocido, `--help` en español y sin `Traceback`.

### Implementación de la US6

- [X] T032 [US6] Implementar en `plugins/editor-videos/motor/editorvideo/perfiles.py`:
  - `orientacion(ancho, alto)` (research R7);
  - `resolver_perfil(perfil, ancho, alto)`, que aplica las reglas de `Seleccion.perfil`, `Seleccion.ancho` y `Seleccion.alto` de data-model.md §3 y devuelve un `PerfilExportacion` con dimensiones concretas.
- [X] T033 [US6] Implementar `plugins/editor-videos/motor/editorvideo/validar.py`:
  - `validar_plan(proyecto, ruta_plan, perfil=None)` devuelve `(plan, avisos)`.
    - Aplica las reglas de `TramoClip.archivo`, `TramoClip.desde` y `TramoClip.hasta` de data-model.md §2.
    - La duración sale del `AnalisisClip` vigente (misma `Huella`); si no lo hay, se usa `ffmpeg.sondear`.
    - Junta todos los errores en un solo `ErrorEsperable`.
    - Añade un aviso de orientación cuando no coincide con el perfil.
    - Nunca escribe nada.
  - `validar_seleccion(proyecto)`: comprueba que exista `plan-<Seleccion.plan_id>.v<Seleccion.plan_version>.json` y lo valida con su perfil.
- [X] T034 [US6] Registrar el subcomando `validar` en `plugins/editor-videos/motor/editorvideo/__main__.py`, con los argumentos de perfil comunes de contracts/README.md y el modo `--seleccion`.

**Punto de control**: el plan de ejemplo es válido y cada regla rechaza con el mensaje correcto.

---

## Fase 6: Historia de usuario 8 - Renderizar el video final (Prioridad: P1)

**Objetivo**: un MP4 listo para la plataforma: dimensiones exactas, H.264 + AAC, `yuv420p`, `+faststart` y −14 LUFS ±1.

**Prueba independiente**: renderizar el plan de ejemplo con cada perfil y comprobar el archivo con ffprobe y ebur128.

### Pruebas de la US8 (escribir primero; deben fallar)

- [X] T035 [P] [US8] Escribir `plugins/editor-videos/tests/contrato/test_seleccionar.py` según contracts/seleccionar.md:
  - escribe `seleccion.json`, que se carga como `Seleccion`;
  - `modo_encuadre` es `rellenar` por defecto;
  - un perfil inválido da código 1 y no se escribe nada.
- [X] T036 [P] [US8] Escribir `plugins/editor-videos/tests/integracion/test_renderizar.py` según contracts/renderizar.md.
  - **Preparación**: el fixture escribe un `AnalisisClip` con segmentos fijos para cada clip, para no depender de US5. `AnalisisClip.huella` se calcula a partir del archivo real (`stat().st_size` y `st_mtime_ns`) y la duración se toma de `sondear`, para que validar y renderizar lo consideren vigente.
  - **Formato por perfil**: `instagram_reel` 1080x1920, `instagram_carrusel` 1080x1350, `tiktok` 1080x1920 y `personalizado` 1280x720, todos con `h264`, `aac` y `yuv420p`.
  - **`+faststart`**: el átomo `moov` va antes que `mdat`.
  - **Duración**: 10,0 ± 0,1 s.
  - **Volumen**: integrado de −14 ± 1 LUFS, medido con `ebur128`.
  - **Encuadre**:
    - `recortar` con `vertical.mp4` en `instagram_reel`: sin franjas negras;
    - `escena.mp4` en el mismo perfil: se rellena y avisa;
    - en el fotograma extraído, la franja superior tiene poca variación (desenfocada).
  - **Subtítulos**: el fotograma en el tiempo de un subtítulo difiere en la zona de ~70 % de la altura del mismo render sin subtítulos.
  - **Nombre**: `Proyecto Ñandú_instagram_reel_plan-a_v1.mp4`.
  - **Errores**:
    - sin selección, error y código 1;
    - final existente sin `--sobrescribir`, error y archivo sin cambios;
    - con `--sobrescribir`, se reemplaza;
    - sin transcripción, aviso y video sin subtítulos;
    - si FFmpeg falla, no queda ningún final a medias.

### Implementación de la US8

- [X] T037 [US8] Implementar `plugins/editor-videos/motor/editorvideo/seleccionar.py` y registrar el subcomando `seleccionar` en `plugins/editor-videos/motor/editorvideo/__main__.py`.
  - Escribe `Seleccion.plan_id`, `Seleccion.plan_version`, `Seleccion.perfil`, `Seleccion.ancho`, `Seleccion.alto`, `Seleccion.modo_encuadre` y `Seleccion.elegido_en` (data-model.md §3).
  - Valida con `validar_plan` antes de escribir.
- [X] T038 [US8] Agregar a `plugins/editor-videos/motor/editorvideo/perfiles.py` los filtros de encuadre de research R7:
  - `recortar` (cubrir y recortar al centro);
  - `rellenar` (fondo a 1/4 de resolución con `boxblur`, reescalado, y el clip encima con `overlay`);
  - si la orientación no coincide, se fuerza `rellenar`;
  - `setsar=1` y los fps de `PerfilExportacion.fps`.
- [X] T039 [US8] Implementar `plugins/editor-videos/motor/editorvideo/subtitulos.py` según research R6:
  - un `.ass` con una frase por evento, a partir de `AnalisisClip.transcripcion` (`Transcripcion.segmentos`, `Segmento.inicio`, `Segmento.fin` y `Segmento.texto`), trasladado a la línea de tiempo del plan y recortado a cada `TramoClip`;
  - estilo de la clarificación del 2026-12-07 (FR-026);
  - `fontsdir` en `config/fuentes/`;
  - el archivo se escribe en `trabajo/temporal/`.
- [X] T040 [US8] Implementar en `plugins/editor-videos/motor/editorvideo/renderizar.py` la función común `componer(proyecto, plan, perfil, modo, calidad)` (research R8):
  - un solo `-filter_complex`: `trim`/`atrim` → encuadre → `setpts`/`asetpts`;
  - `anullsrc` para los tramos cuyo `AnalisisClip.tiene_audio` es falso (o según `sondear`);
  - `concat` y luego `subtitles` con ruta relativa y `cwd=trabajo/temporal` (riesgo 4);
  - la previsualización (US7) también usa esta función.
- [X] T041 [US8] Implementar `renderizar(proyecto, sobrescribir)` en `plugins/editor-videos/motor/editorvideo/renderizar.py`.
  - Valida con `validar_seleccion`.
  - Normaliza el volumen con `loudnorm` en dos pasadas, con objetivo `configuracion.loudness_objetivo` (research R9).
  - Codifica el final según research R8: `libx264 -preset fast -crf 20`, `yuv420p`, `+faststart` y AAC 192k a 48 kHz.
  - Nombra el archivo según data-model.md §7.
  - Escribe primero en `trabajo/temporal/` y luego mueve el archivo; limpia los temporales.
  - Avisos de orientación y de falta de transcripción.
- [X] T042 [US8] Registrar el subcomando `renderizar` con `--sobrescribir` en `plugins/editor-videos/motor/editorvideo/__main__.py`, con los mensajes de contracts/renderizar.md.

**Punto de control**: P1 completa. Flujo mínimo: proyecto → material → validar → seleccionar → video final.

---

## Fase 7: Historia de usuario 1 - Verificar el entorno (Prioridad: P2)

**Objetivo**: decir qué falta y cómo instalarlo, sin trazas y solo con la biblioteca estándar.

**Prueba independiente**: ejecutar la verificación con el `PATH` normal y con un `PATH` sin ffmpeg.

### Pruebas de la US1 (escribir primero; deben fallar)

- [X] T043 [P] [US1] Escribir `plugins/editor-videos/tests/contrato/test_verificar_entorno.py` según contracts/verificar_entorno.md:
  - con un entorno completo, `Resultado: listo` y código 0;
  - con un `PATH` sin ffmpeg, el comando de instalación del sistema actual (winget, brew o apt), código distinto de 0 y sin `Traceback`;
  - ejecutado con `python -I -S`, sin site-packages, funciona igual (FR-003);
  - todos los mensajes están en español.

### Implementación de la US1

- [X] T044 [US1] Implementar `plugins/editor-videos/scripts/verificar_entorno.py` según research R13, usando solo la biblioteca estándar:
  - Python ≥ 3.10, ffmpeg y ffprobe;
  - comandos de instalación por `platform.system()`;
  - `--datos` informa el estado del venv y de los extras sin cambiar el resultado;
  - nunca instala nada.

**Punto de control**: la US1 pasa sus pruebas.

---

## Fase 8: Historia de usuario 5 - Analizar el material (Prioridad: P2)

**Objetivo**: un JSON de análisis por clip, con duración, escenas y transcripción, que no repite trabajo.

**Prueba independiente**: analizar `proyecto_prueba` con `simulado` y compararlo contra ffprobe y los valores conocidos.

### Pruebas de la US5 (escribir primero; deben fallar)

- [X] T045 [P] [US5] Escribir `plugins/editor-videos/tests/unitarias/test_transcriptores.py`:
  - `simulado` devuelve una `Transcripcion` fija y válida;
  - un clip sin audio da segmentos vacíos;
  - `registro` respeta la prioridad `--transcriptor` > `modelos.yaml`;
  - si `whisper_local` no está instalado, el resultado es `None` más un aviso en español (principio III).
- [X] T046 [P] [US5] Escribir `plugins/editor-videos/tests/integracion/test_analizar.py` según contracts/analizar.md:
  - hay un JSON válido por clip;
  - `duracion_s` coincide con ffprobe (±0,05 s);
  - el corte de `escena.mp4` está en 4,0 ± 0,2 s;
  - `mudo.mp4` tiene `tiene_audio: false` y la transcripción vacía;
  - una segunda ejecución da `Sin cambios` y no cambia `generado_en`, mientras que `--forzar` reanaliza;
  - un archivo no legible da error para ese clip, pero los demás se analizan;
  - los hashes de `entrada/` no cambian.

### Implementación de la US5

- [X] T047 [P] [US5] Implementar `plugins/editor-videos/motor/editorvideo/proveedores/base.py`: solo el `Protocol` `Transcriptor` con `transcribir(ruta, idioma) -> Transcripcion` (principio XIII).
- [X] T048 [P] [US5] Implementar `plugins/editor-videos/motor/editorvideo/proveedores/simulado.py`:
  - segmentos fijos en español según el nombre del clip, dentro de su duración;
  - `Transcripcion.proveedor = "simulado"`.
- [X] T049 [P] [US5] Implementar `plugins/editor-videos/motor/editorvideo/proveedores/whisper_local.py`:
  - importa faster-whisper de forma diferida;
  - modelo y dispositivo según data-model.md §5;
  - `word_timestamps=True` para llenar `Segmento.palabras`;
  - modelos en `${CLAUDE_PLUGIN_DATA}/modelos`;
  - si falta el paquete o `CLAUDE_PLUGIN_DATA`, se marca como no disponible.
- [X] T050 [US5] Implementar `plugins/editor-videos/motor/editorvideo/proveedores/registro.py` según research R11: elige el proveedor por argumento o por `ConfiguracionModelos.transcripcion.proveedor` y devuelve el transcriptor, o `None` con un aviso.
- [X] T051 [P] [US5] Implementar `plugins/editor-videos/motor/editorvideo/escenas.py` según research R3:
  - `scdet` con umbral 10 y `metadata=print`;
  - lee `lavfi.scd.time` y arma una lista de `Escena` que cubre `[0, AnalisisClip.duracion_s]`.
- [X] T052 [US5] Implementar `plugins/editor-videos/motor/editorvideo/analizar.py`.
  - Para cada clip de `entrada/originales/`, construye un `AnalisisClip` con `AnalisisClip.duracion_s`, `AnalisisClip.fps`, `AnalisisClip.ancho`, `AnalisisClip.alto`, `AnalisisClip.tiene_audio`, `AnalisisClip.transcripcion`, `AnalisisClip.escenas`, `AnalisisClip.aviso` y `AnalisisClip.generado_en`.
  - Omite el clip si `AnalisisClip.huella` y `AnalisisClip.version_esquema` coinciden (research R5).
  - Escribe en `trabajo/analisis/<clip>.json`.
- [X] T053 [US5] Registrar el subcomando `analizar` con `--transcriptor` y `--forzar` en `plugins/editor-videos/motor/editorvideo/__main__.py`, con los mensajes de contracts/analizar.md.

**Punto de control**: la US5 pasa sus pruebas. La validación y el render usan ahora el análisis vigente.

---

## Fase 9: Historia de usuario 7 - Previsualizar un plan (Prioridad: P2)

**Objetivo**: una vista rápida de baja resolución de cada propuesta.

**Prueba independiente**: previsualizar el plan de ejemplo y medir la resolución y la duración.

### Pruebas de la US7 (escribir primero; deben fallar)

- [X] T054 [P] [US7] Escribir `plugins/editor-videos/tests/integracion/test_previsualizar.py` según contracts/previsualizar.md:
  - `salida/propuestas/plan-a.mp4` tiene el lado corto ≤ 540 px y ambos lados pares (304x540 en `instagram_reel`);
  - la duración es 10,0 ± 0,1 s;
  - lleva subtítulos si están activados;
  - sin transcripción, da un aviso y sale sin subtítulos;
  - con un plan inválido, no se crea ningún video y el código es 1;
  - usa el perfil de `seleccion.json` si existe;
  - se sobrescribe sin preguntar.

### Implementación de la US7

- [X] T055 [US7] Implementar `plugins/editor-videos/motor/editorvideo/previsualizar.py` con `renderizar.componer(..., calidad="previsualizacion")` (research R8):
  - lado corto escalado a 540 px, con el otro lado par;
  - `-preset ultrafast -crf 30`;
  - `loudnorm` en una pasada;
  - valida antes con `validar_plan` (principio II).
- [X] T056 [US7] Registrar el subcomando `previsualizar` en `plugins/editor-videos/motor/editorvideo/__main__.py`: argumentos de perfil opcionales; por defecto la selección o `instagram_reel` con `rellenar`.

**Punto de control**: la US7 pasa sus pruebas.

---

## Fase 10: Historia de usuario 9 - Esqueleto del plugin (Prioridad: P2)

**Objetivo**: un plugin instalable y válido desde el primer día.

**Prueba independiente**: `claude plugin validate` y la revisión de la estructura.

### Pruebas de la US9 (escribir primero; deben fallar)

- [X] T057 [P] [US9] Escribir `plugins/editor-videos/tests/integracion/test_plugin.py` según contracts/plugin.md:
  - `claude plugin validate plugins/editor-videos` termina sin errores;
  - si `claude` no está en el `PATH`, la prueba se salta en el trabajo diario, pero **falla** cuando existe `EDITORVIDEO_ENTREGA=1`. Ese modo solo se usa en el computador del desarrollador antes de publicar; nunca se exige en el equipo del cliente, que no tiene Claude Code;
  - `plugin.json` tiene `name: editor-videos`;
  - no hay ningún directorio `bin` ni ningún `CLAUDE.md` dentro del plugin;
  - el plugin pesa menos de 200 MB y tiene menos de 5.000 archivos.

### Implementación de la US9

- [X] T058 [P] [US9] Crear `plugins/editor-videos/.claude-plugin/plugin.json` con `name`, `description` en español y `version: 0.1.0`, sin skills ni comandos.
- [X] T059 [P] [US9] Escribir `plugins/editor-videos/README.md` en español, con la estructura de contracts/plugin.md: requisitos, verificar, instalar y el ejemplo completo con el material de prueba.

**Punto de control**: la US9 pasa sus pruebas.

---

## Fase 11: Historia de usuario 2 - Instalar dependencias (Prioridad: P3)

**Objetivo**: un venv propio en la carpeta de datos del plugin, con instalación idempotente.

**Prueba independiente**: instalar dos veces en una carpeta temporal.

### Pruebas de la US2 (escribir primero; deben fallar)

- [X] T060 [P] [US2] Escribir `plugins/editor-videos/tests/integracion/test_instalar.py` según contracts/instalar.md, con el marcador `red`:
  - crea `venv` e `instalacion.json`;
  - la segunda ejecución da `Ya estaba instalado` sin ejecutar pip (`instalacion.json` y el venv conservan su `mtime`);
  - con `PIP_CACHE_DIR` apuntando a una carpeta vacía, esa carpeta sigue vacía después de instalar (RNF-003);
  - sin `--extras`, `faster_whisper` no puede importarse desde el venv;
  - sin `--datos` ni `CLAUDE_PLUGIN_DATA`, da error en español y código 1.

### Implementación de la US2

- [X] T061 [US2] Implementar `plugins/editor-videos/scripts/instalar.py` según research R12, usando solo la biblioteca estándar:
  - `venv` en `<datos>/venv`;
  - `pip install --no-cache-dir <plugin>/motor[extras]`, con `PIP_DISABLE_PIP_VERSION_CHECK=1`, para no escribir fuera de `<datos>` (RNF-003);
  - `instalacion.json` con el hash de `pyproject.toml` y los extras;
  - no hace nada si no hubo cambios.

**Punto de control**: todas las historias funcionan por separado.

---

## Fase 12: Extremo a extremo y aspectos transversales

**Propósito**: probar el flujo completo, las rutas con espacios y acentos, los requisitos no
funcionales y el rendimiento.

- [X] T062 [P] Escribir `plugins/editor-videos/tests/integracion/test_rutas_espacios_acentos.py`. Es la prueba dedicada a rutas con espacios y acentos.
  - **Preparación**:
    - proyecto en `Mis Videos/Edición Ñandú — prueba/`;
    - los clips de prueba se copian con nombres como `toma ñandú 1.mp4` y `Entrevista Ñandú.mp4`;
    - se escribe un plan que los usa.
  - **Recorrido**: `crear-proyecto`, `analizar --transcriptor simulado`, `validar`, `seleccionar`, `previsualizar` y `renderizar` con subtítulos (riesgo 4: `.ass` en `cwd`).
  - **Comprobaciones**: códigos 0, archivos esperados y un nombre final con acentos.
- [X] T063 [P] Escribir `plugins/editor-videos/tests/integracion/test_flujo_completo.py`. Es la prueba de extremo a extremo y hace todo en **una sola función de prueba** (RNF-004, SC-001):
  1. `generar-prueba`.
  2. `analizar --transcriptor simulado`.
  3. `validar plan-a.v1.json`.
  4. `previsualizar`.
  5. `seleccionar --perfil instagram_reel`.
  6. `renderizar`.

  `seleccionar` es el requisito del render (FR-028). Se comprueban las salidas de quickstart.md §2:
  - 3 análisis;
  - `plan-a.mp4` de 304x540;
  - un final de 1080x1920, 10,0 ± 0,1 s y −14 ± 1 LUFS.
- [X] T064 [P] Escribir `plugins/editor-videos/tests/integracion/test_escritura_acotada.py` (RNF-003):
  - durante el flujo completo, `TMP`, `TEMP` y `TMPDIR` apuntan a una carpeta vacía que debe seguir vacía;
  - fuera del proyecto y de `--datos` no aparece ningún archivo dentro de `tmp_path`.
- [X] T065 [P] Escribir `plugins/editor-videos/tests/contrato/test_ayuda.py` (RNF-001): `--help` de los siete subcomandos y de los dos scripts está en español y sin textos de argparse en inglés.
- [X] T066 Escribir `plugins/editor-videos/tests/integracion/test_rendimiento.py`, con el marcador `lento` (FR-020, FR-031, SC-006, SC-008):
  - se salta salvo que exista `EDITORVIDEO_EQUIPO_REFERENCIA=1`, la señal de que se está en el equipo de referencia (portátil de 4 núcleos, 8 GB de RAM, sin tarjeta gráfica dedicada);
  - al ejecutarse, imprime núcleos (`os.cpu_count()`), RAM, sistema operativo y versión de FFmpeg junto con los tiempos medidos;
  - con un plan de 60 s (clips de prueba alargados), el render final tarda ≤ 120 s;
  - la previsualización del mismo plan tarda ≤ 1/3 del tiempo del render final.
- [X] T067 [P] Actualizar `docs/plan-consolidado.md`, secciones 4 y 8, para cerrar los pendientes de la constitución:
  - `proveedores/base.py` define solo `Transcriptor`, y las demás interfaces se crean cuando una feature las use;
  - sin transcriptor disponible, el flujo sigue sin subtítulos y avisa.
- [X] T068 [P] Crear `.github/workflows/pruebas.yml`: integración continua en Windows, macOS y Linux (principio IV, FR-030).
  - Se ejecuta en cada `push` y en cada pull request a `main`.
  - Matriz: `windows-latest`, `macos-latest` y `ubuntu-latest` × Python `3.10` y `3.12`.
  - Instala FFmpeg en cada sistema: `choco install ffmpeg -y` en Windows, `brew install ffmpeg` en macOS y `sudo apt-get install -y ffmpeg` en Ubuntu.
  - Instala el motor con `pip install -e "plugins/editor-videos/motor[dev]"`.
  - Ejecuta `pytest plugins/editor-videos/tests -m "not lento and not red"`.
  - Si una combinación falla, las demás terminan igual (`fail-fast: false`), para ver qué sistemas fallan.
- [ ] T069 Revisión final antes de publicar, en el computador del desarrollador (nunca en el del cliente); corregir lo que falle:
  - ejecutar `EDITORVIDEO_ENTREGA=1 pytest plugins/editor-videos/tests`, con `claude plugin validate` obligatorio (principio V);
  - confirmar que la integración continua de T068 pasa en Windows, macOS y Linux;
  - recorrer `specs/001-motor-basico/quickstart.md` a mano en Windows;
  - ejecutar `claude --plugin-dir ./plugins/editor-videos` y confirmar con `/plugin` que aparece `editor-videos` (FR-034);
  - **Cowork** (riesgo 1 de `docs/plan-consolidado.md` §19): empaquetar `plugins/editor-videos/` como zip, instalarlo desde la app de Claude en Cowork y confirmar que aparece como `editor-videos`. En la feature 1 solo se comprueba la instalación; el flujo completo desde el chat se prueba en la feature 2.

---

## Dependencias y orden de ejecución

### Dependencias entre fases

- **Preparación (F1)**: sin dependencias.
- **Base (F2)**: depende de F1 y **bloquea** todas las historias.
- **US3 (F3)**: depende de F2.
- **US4 (F4)**: depende de US3, porque usa `Proyecto.crear()`.
- **US6 (F5)**, **US8 (F6)**, **US5 (F8)** y **US7 (F9)**: dependen de US4, porque sus pruebas usan el fixture `proyecto_prueba`.
- **US8**: depende además de US6 (`validar_plan` y `validar_seleccion`).
- **US7**: depende de US8 (`renderizar.componer`).
- **US1 (F7)**, **US9 (F10)** y **US2 (F11)**: solo dependen de F2. Son scripts y archivos independientes del motor.
- **Transversal (F12)**: depende de todas las historias, salvo T068.
- **T068 (integración continua)**: conviene hacerla apenas termine la fase 2, para que los fallos en macOS o Linux aparezcan desde las primeras historias y no al cerrar la feature.

### Dentro de cada historia

- Las pruebas se escriben primero y deben fallar.
- Después van los modelos o utilidades, luego los módulos y por último el registro en `__main__.py`.
- `__main__.py` se edita en muchas tareas: no se marca `[P]` entre historias.

### Oportunidades de trabajo en paralelo

- **F1**: T003, T004 y T005.
- **F2**: las pruebas T006–T011 en paralelo; luego T012–T019 en paralelo, porque son archivos distintos.
- **Tras F2**: US1 (T043–T044), US9 (T057–T059) y US2 (T060–T061) en paralelo con la cadena P1.
- **US5**: T047, T048, T049 y T051 en paralelo.
- **F12**: T062–T065, T067 y T068 en paralelo.

---

## Ejemplo de trabajo en paralelo: base (F2)

```bash
# Pruebas primero, en paralelo:
Tarea: "T008 Pruebas de esquemas en plugins/editor-videos/tests/unitarias/test_esquemas.py"
Tarea: "T009 Pruebas de ffmpeg en plugins/editor-videos/tests/unitarias/test_ffmpeg.py"
Tarea: "T010 Pruebas de configuración en plugins/editor-videos/tests/unitarias/test_configuracion.py"

# Luego los esquemas, en paralelo:
Tarea: "T017 esquemas/analisis.py"
Tarea: "T018 esquemas/plan.py"
Tarea: "T019 esquemas/seleccion.py"
```

## Ejemplo de trabajo en paralelo: US5

```bash
Tarea: "T045 test_transcriptores.py"   y   Tarea: "T046 test_analizar.py"
Tarea: "T047 proveedores/base.py"  Tarea: "T048 proveedores/simulado.py"
Tarea: "T049 proveedores/whisper_local.py"  Tarea: "T051 escenas.py"
```

---

## Estrategia de implementación

### Primero el MVP (P1: US3 → US4 → US6 → US8)

1. F1 y F2.
2. US3, US4, US6 y US8.
3. **Parar y validar**: proyecto → material → validar → seleccionar → renderizar da un video final correcto.

### Entrega incremental

1. MVP (P1).
2. **US1**: el cliente sabe qué le falta.
3. **US5**: análisis real y subtítulos desde la transcripción.
4. **US7**: previsualización.
5. **US9**: plugin validado.
6. **US2**: instalación.
7. **F12**: extremo a extremo, rutas con acentos, rendimiento y cierre de pendientes.

---

## Notas

- `[P]` indica archivos distintos sin dependencias pendientes.
- Cada tarea se marca completa solo con sus pruebas pasando (principio XII).
- Hacer un commit por tarea o por grupo lógico.
- Los identificadores van en español sin tildes ni ñ. Los mensajes, la ayuda y los textos llevan ortografía completa (principio VII).
