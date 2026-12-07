# Investigación (fase 0): Motor básico de edición

El contexto técnico no dejó ningún NEEDS CLARIFICATION: el stack lo fijó el usuario y la spec
quedó clarificada el 2026-12-07. Este documento registra las decisiones de diseño que la spec
deja abiertas.

## R1. Forma de la CLI

- **Decisión**: un paquete `editorvideo` con subcomandos de argparse. Todos reciben la ruta
  del proyecto como primer argumento posicional:

  ```text
  crear-proyecto PROYECTO
  generar-prueba PROYECTO
  analizar PROYECTO [--transcriptor] [--forzar]
  validar PROYECTO PLAN [--perfil ...]
  seleccionar PROYECTO PLAN --perfil ...
  previsualizar PROYECTO PLAN [--perfil ...]
  renderizar PROYECTO [--sobrescribir]
  ```

  `PLAN` es un nombre de archivo de `trabajo/planes/` o una ruta.
- **Códigos de salida**:
  - 0: correcto.
  - 1: error esperable, con mensaje en español en stderr y sin traza.
  - 2: uso incorrecto, el código propio de argparse.
- **Justificación**: la ruta explícita del proyecto evita adivinarla desde la ruta del plan,
  y los mismos argumentos de perfil sirven para validar, seleccionar y previsualizar.
- **Alternativas descartadas**:
  - Salida `--json`: ningún consumidor la necesita en la feature 1 (XIII).
  - Inferir el proyecto desde `PLAN`: es frágil si el plan está fuera de `trabajo/planes/`.

## R2. Errores sin trazas

- **Decisión**: el código del motor lanza `ErrorEsperable(mensaje)` para todo error previsto.
  `__main__` lo captura, imprime `Error: <mensaje>` en stderr y sale con 1.
  - Cualquier otra excepción se considera un fallo inesperado: se muestra un mensaje genérico
    en español con la ruta de un registro en `trabajo/registro.txt`, también sin traza en
    pantalla.
  - Los errores de validación de Pydantic se traducen a líneas
    `clips[2].hasta (clip «entrevista.mp4»): …`.
- **Justificación**: cumple RNF-002 y el principio II.
- **Alternativa descartada**: mostrar el mensaje original de Pydantic, porque está en inglés y
  es técnico.

## R3. Escenas

- **Decisión**: detectar escenas con el filtro `scdet` de FFmpeg (umbral 10), leyendo
  `lavfi.scd.time` de la salida de `metadata=print`. Las escenas se construyen como tramos entre
  cortes.
- **Justificación**: §4 lo indica y no agrega dependencias (XIII). Cuando la escena cambia de
  `testsrc` a `smptebars` se detecta en el fotograma exacto, dentro de ±0,2 s.
- **Alternativa descartada**: PySceneDetect, porque es una dependencia más para algo que FFmpeg
  ya resuelve.

## R4. Duración y metadatos

- **Decisión**: obtener los metadatos de `ffprobe -show_format -show_streams -of json`.
  - `duracion_s` se toma de `format.duration`.
  - `ancho`, `alto` y `fps` se toman del primer flujo de video; `fps` sale de `avg_frame_rate`.
  - `tiene_audio` indica si existe un flujo de audio.
- **Justificación**: FR-012 exige coincidir con ffprobe (±0,05 s), así que se usa la misma
  fuente.

## R5. Reanálisis sin repetir trabajo

- **Decisión**: el análisis guarda una `huella` con `tamano_bytes` y `modificado_ns` del clip,
  más la `version_esquema`. Si las tres coinciden, el clip no se reanaliza. `--forzar` ignora la
  huella.
- **Justificación**: es barato y suficiente para FR-016.
- **Alternativa descartada**: un hash del contenido, porque es lento con videos grandes.

## R6. Subtítulos: generación y fuente

- **Decisión**:
  - Generar un `.ass` por render, con una frase por evento, a partir de los segmentos de
    transcripción de cada tramo del plan. Los tiempos se trasladan del clip a la línea de tiempo
    del video, y las frases que quedan fuera del tramo se recortan.
  - Incrustarlo con el filtro `subtitles`, usando una ruta relativa y el `cwd` en
    `trabajo/temporal/` (riesgo 4 de §19).
  - Estilo predeterminado, según la clarificación:
    - negrita, blanco (`&H00FFFFFF`) con borde negro de 3 px;
    - alineación 8 (centro superior) con `MarginV` = 70 % de la altura, para que el texto quede
      a ~70 % del cuadro;
    - tamaño = 5 % de la altura.
  - Fuente: se empaqueta una sola fuente libre sin serifa en negrita, con licencia OFL, de
    menos de 200 KB, en `config/fuentes/`, y se pasa con `fontsdir`.
- **Justificación**:
  - Empaquetar la fuente garantiza el mismo resultado en Windows, macOS y Linux, porque las
    fuentes del sistema varían entre los tres.
  - Una fuente es un archivo de datos, no un binario ejecutable, así que respeta el principio V.
- **Alternativa descartada**: usar Arial del sistema. No existe en todos los Linux de Cowork
  y la sustitución de fontconfig cambia el tamaño.

## R7. Encuadre y orientación

- **Decisión**:
  - **Orientación**: vertical si alto > ancho, horizontal si ancho > alto, y cuadrado si son
    iguales.
  - Si la orientación del clip no coincide con la del perfil, se usa `rellenar` sin importar
    el `modo_encuadre` y se avisa en español (clarificación 1).
  - **`recortar`**: escala para cubrir el cuadro y recorta al centro (`scale=...:force_original_aspect_ratio=increase,crop`).
  - **`rellenar`**:
    - el fondo es el mismo clip escalado a 1/4, desenfocado con `boxblur` y vuelto a escalar
      al cuadro;
    - encima va el clip escalado para caber (`force_original_aspect_ratio=decrease`) y centrado
      con `overlay`.
  - Todos los tramos se normalizan a `setsar=1` y a los fps del perfil.
- **Justificación**: desenfocar a 1/4 de resolución reduce mucho el costo del filtro y ayuda a
  cumplir FR-031.

## R8. Composición y codificación

- **Decisión**:
  - Un solo comando de FFmpeg por render, con `-filter_complex`:
    - cada tramo pasa por `trim`/`atrim` → encuadre → `setpts`/`asetpts`;
    - los tramos se unen con `concat`;
    - luego se incrustan los subtítulos.
  - Los clips sin audio reciben silencio generado con `anullsrc`, de la misma duración.
  - **Final**: `libx264 -preset fast -crf 20 -pix_fmt yuv420p -movflags +faststart`, más
    `aac 192k 48 kHz` estéreo, a 30 fps.
  - **Previsualización**: `-preset ultrafast -crf 30`, con el lado corto escalado a 540 px y el
    otro lado par.
- **Justificación**:
  - `fast` y CRF 20 dan buena calidad dentro de 2 min por minuto en una CPU de 4 núcleos.
  - `ultrafast` a 540 px queda muy por debajo de 1/3 del tiempo del final.
  - `+faststart` permite la reproducción progresiva que pide FR-022.
- **Alternativa descartada**: renderizar cada tramo por separado y unirlos con el demuxer
  `concat`. Genera archivos intermedios, es más lento y produce saltos de audio.

## R9. Volumen −14 LUFS ±1

- **Decisión**: hacer una normalización `loudnorm` en dos pasadas.
  - La pasada 1 mide sobre el audio ya compuesto (`loudnorm=print_format=json`, sin video).
  - La pasada 2 aplica `loudnorm` lineal con los valores medidos durante el render final.
  - Objetivo: `I=-14:TP=-1.5:LRA=11`.
  - El valor de `loudness_objetivo_lufs` sale de `config/empresa.yaml` del espacio de trabajo
    si existe; si no, se usa −14.
  - La previsualización usa una sola pasada.
- **Justificación**: una sola pasada dinámica no garantiza ±1 LUFS de forma consistente. Las
  dos pasadas con `linear=true` sí lo hacen. Esto no es "audio" de la feature 3 (música,
  efectos, ducking), sino un requisito de la HU8.

## R10. Material de prueba determinista

- **Decisión**: `prueba.py` crea un proyecto con tres clips, generados con
  `-fflags +bitexact -flags:v +bitexact -flags:a +bitexact -map_metadata -1 -threads 1`:
  - **`escena.mp4`**: 1280x720, `testsrc` durante 4 s y luego `smptebars` durante 3 s, con un
    tono de 440 Hz. El cambio de escena está en 4,0 s.
  - **`vertical.mp4`**: 720x1280, `testsrc2` durante 5 s, con un tono de 660 Hz.
  - **`mudo.mp4`**: 1280x720, `color` + `testsrc` durante 3 s, sin audio. Sirve para el caso
    límite del clip sin audio.

  Además escribe:
  - `entrada/solicitud.txt` de ejemplo;
  - `trabajo/planes/plan-a.v1.json`, que pasa la validación.

  El transcriptor `simulado` produce su texto fijo a partir del nombre del clip, así que no se
  guarda ninguna transcripción de prueba.
- **Justificación**:
  - Las banderas `bitexact` y un solo hilo dan salidas idénticas byte a byte con la misma
    versión de FFmpeg (FR-010).
  - El clip vertical cubre los clips mezclados (clarificación 1).
  - Cumple "al menos 2 clips con audio".
- **No sobrescribir**: si alguno de esos archivos ya existe, `generar-prueba` se niega salvo
  con `--sobrescribir`, y en ese caso solo regenera esos archivos (SC-007; `entrada/` es del
  cliente).
- **Riesgo**: la identidad byte a byte solo está garantizada con la misma versión de FFmpeg. La
  prueba compara dos ejecuciones en el mismo equipo.

## R11. Transcripción y respaldo

- **Decisión**:
  - `proveedores/base.py` define un `Protocol` `Transcriptor` con
    `transcribir(ruta, idioma) -> Transcripcion`.
  - Hay dos implementaciones:
    - **`simulado`**: segmentos fijos por clip, con texto en español y tiempos dentro de la
      duración.
    - **`whisper_local`**: faster-whisper, modelo `small`, CPU, `word_timestamps=True`, con el
      modelo descargado en `${CLAUDE_PLUGIN_DATA}/modelos`.
  - `registro.py` elige con este orden de prioridad: `--transcriptor`, luego `modelos.yaml`
    (por defecto `whisper_local`).
  - Si `whisper_local` no está instalado:
    - el análisis guarda `transcripcion: null` con un `aviso`;
    - la CLI avisa en español, sale con 0 y sigue (principio III);
    - si el plan activa subtítulos sin transcripción, previsualizar y renderizar avisan y
      siguen sin subtítulos.
- **Justificación**: `simulado` es necesario para las pruebas (riesgo 6), y `whisper_local`
  hace real el extra `[local]` de la HU2. No hay otras implementaciones (XIII).

## R12. Instalación idempotente

- **Decisión**: `instalar.py --datos <dir> [--extras local]`.
  - Si no se pasa `--datos`, usa la variable `CLAUDE_PLUGIN_DATA`; si tampoco existe, da un
    error en español.
  - Crea `<datos>/venv` con `venv` si no existe.
  - Instala el paquete `motor/` con sus extras mediante `pip install --no-cache-dir`, con
    `PIP_DISABLE_PIP_VERSION_CHECK=1`, para no escribir cachés fuera de `<datos>` (RNF-003).
  - Guarda en `<datos>/instalacion.json` el hash de `pyproject.toml` y los extras instalados.
    Si coinciden, no reinstala.
- **Justificación**: cumple FR-004, FR-005 y FR-006 sin depender de nada fuera de la
  biblioteca estándar. Según §3, `${CLAUDE_PLUGIN_DATA}` no existe en el Bash tool, así que el
  skill de la feature 2 pasará la ruta con `--datos`.

## R13. Verificación del entorno

- **Decisión**: `verificar_entorno.py [--datos <dir>]`.
  - Comprueba Python ≥ 3.10 y busca `ffmpeg` y `ffprobe` con `shutil.which`, ejecutando
    `-version`.
  - Si falta algo, imprime el comando de instalación según `platform.system()`:
    - `winget install Gyan.FFmpeg`
    - `brew install ffmpeg`
    - `sudo apt install ffmpeg`
  - Cuando recibe `--datos`, informa también el estado del venv y de los extras. Esto es solo
    información y no cambia el resultado "listo".
  - Nunca instala nada.
  - Se excluyen Hyperframes, Node, Chrome y yt-dlp, que pertenecen a otras features.
- **Justificación**: la HU1 define "listo" con Python, ffmpeg y ffprobe. Con eso la
  verificación puede ejecutarse antes de instalar.

## R14. Pruebas

- **Decisión**:
  - Un fixture de sesión genera el proyecto de prueba una sola vez en
    `tmp_path_factory / "Mis Videos" / "Proyecto Ñandú"`.
  - **Pruebas unitarias**: esquemas, validación con planes mutados, nombres de archivo y
    orientación.
  - **Pruebas de contrato**: la CLI se invoca con `subprocess`; se comprueban `--help` en
    español, los códigos de salida y la ausencia de `Traceback`.
  - **Pruebas de integración**:
    - análisis contra ffprobe;
    - corte a ±0,2 s;
    - dimensiones y códecs con ffprobe;
    - duración ±0,1 s;
    - LUFS con `ebur128`;
    - flujo completo en una sola prueba (RNF-004).
  - Las pruebas que dependen del sistema se saltan si falta lo necesario:
    - `claude plugin validate` y `claude --plugin-dir`, si `claude` no está en el PATH;
    - la prueba de rendimiento (`@pytest.mark.lento`), fuera del equipo de referencia.
  - La falta de ffmpeg se simula con un `PATH` vacío.
- **Justificación**: cumple el principio XII y §21 (cada criterio corresponde a una prueba
  pytest).
