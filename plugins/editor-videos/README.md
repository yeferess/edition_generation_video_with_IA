# editor-videos

Plugin para Claude (Cowork y Claude Code) que edita videos ya grabados a partir de una
solicitud en texto. Claude escribe un plan de edición en JSON; el motor de Python lo valida y
lo renderiza con FFmpeg.

En esta versión (0.1.0) el plugin trae el **motor básico**: analizar el material, validar
planes, previsualizarlos y renderizar el video final. Las skills para usarlo desde el chat
llegan en la siguiente versión.

## Requisitos

- **Python 3.10 o superior.**
- **FFmpeg y ffprobe** en el `PATH`:
  - Windows: `winget install Gyan.FFmpeg`
  - macOS: `brew install ffmpeg-full && brew link --force --overwrite ffmpeg-full`
    (el `ffmpeg` básico de Homebrew no trae libass y no puede incrustar subtítulos)
  - Linux: `sudo apt install ffmpeg`
- Opcional: el extra `local` (faster-whisper) para transcribir la voz y generar subtítulos.
  Sin él, todo funciona igual, pero los videos salen sin subtítulos.

## Verificar el entorno

Solo usa la biblioteca estándar de Python, así que funciona antes de instalar nada. Nunca
instala nada: si falta algo, dice cómo instalarlo.

```bash
python scripts/verificar_entorno.py
```

Comprueba también que FFmpeg pueda incrustar subtítulos (filtro `subtitles`, de libass).
Si todo está bien, termina con `Resultado: listo`. Con `--datos DIR` informa además si el
entorno del plugin ya está instalado en esa carpeta.

## Instalar

Crea un entorno de Python propio dentro de la carpeta de datos del plugin y no escribe nada
fuera de ella. Si se ejecuta otra vez sin cambios, no reinstala nada.

```bash
python scripts/instalar.py --datos "<carpeta de datos>"
python scripts/instalar.py --datos "<carpeta de datos>" --extras local   # con transcripción
```

Si no se pasa `--datos`, se usa la variable `CLAUDE_PLUGIN_DATA`.

Después, el motor se ejecuta con el Python de ese entorno:

- Windows: `"<carpeta de datos>\venv\Scripts\python.exe" -m editorvideo --help`
- macOS y Linux: `"<carpeta de datos>/venv/bin/python" -m editorvideo --help`

En los ejemplos de abajo, `python` es ese Python.

## Ejemplo completo con el material de prueba

El material de prueba son tres clips sintéticos (uno horizontal con un cambio de escena en el
segundo 4, uno vertical y uno sin audio), una solicitud y un plan de ejemplo. Las rutas pueden
tener espacios y acentos.

```bash
# 1. Crear el proyecto con el material de prueba
python -m editorvideo generar-prueba "Mis Videos/proyectos/Proyecto Ñandú"

# 2. Analizar los clips (duración, escenas y transcripción)
python -m editorvideo analizar "Mis Videos/proyectos/Proyecto Ñandú" --transcriptor simulado

# 3. Validar el plan de ejemplo (nunca lo modifica)
python -m editorvideo validar "Mis Videos/proyectos/Proyecto Ñandú" plan-a.v1.json

# 4. Elegir el plan y el formato de salida
python -m editorvideo seleccionar "Mis Videos/proyectos/Proyecto Ñandú" plan-a.v1.json --perfil instagram_reel

# 5. Ver una previsualización rápida
python -m editorvideo previsualizar "Mis Videos/proyectos/Proyecto Ñandú" plan-a.v1.json

# 6. Renderizar el video final
python -m editorvideo renderizar "Mis Videos/proyectos/Proyecto Ñandú"
```

Resultado:

- `salida/propuestas/plan-a.mp4`: la previsualización, de 304x540.
- `salida/final/Proyecto Ñandú_instagram_reel_plan-a_v1.mp4`: el video final, de 1080x1920,
  10 s, H.264 + AAC y volumen normalizado a −14 LUFS.

## Formatos de salida

| Perfil | Tamaño |
|---|---|
| `instagram_reel` | 1080x1920 |
| `instagram_carrusel` | 1080x1350 |
| `tiktok` | 1080x1920 |
| `personalizado` | `--ancho N --alto N` (pares) |

Con `--modo-encuadre recortar` el clip llena el cuadro; con `rellenar` (el predeterminado) se ve
completo sobre un fondo desenfocado. Un clip cuya orientación no coincide con la del formato
siempre se rellena, y el motor lo avisa.

## Estructura de un proyecto

```text
<proyecto>/
├── entrada/      originales/, referencias/, ejemplos/ y solicitud.txt (del cliente; el motor no los toca)
├── trabajo/      análisis, planes, selección y temporales
└── salida/       propuestas/ (previsualizaciones) y final/ (entregas)
```

## Licencias

La fuente de los subtítulos (`config/fuentes/Roboto-Bold.ttf`) se distribuye con la licencia
SIL Open Font License 1.1 (`config/fuentes/OFL.txt`).
