# Guía rápida de validación: Motor básico de edición

Esta guía demuestra que la feature 1 funciona de punta a punta, con material sintético. Los
detalles de cada comando están en [contracts/](contracts/README.md) y los de los archivos, en
[data-model.md](data-model.md).

## Requisitos previos

- Python ≥ 3.10, ffmpeg y ffprobe en el `PATH`.
- Para la HU9: Claude Code (`claude`) en el `PATH`.
- Se ejecuta desde la raíz del repositorio.

## 1. Entorno e instalación (HU1, HU2)

```bash
python plugins/editor-videos/scripts/verificar_entorno.py
# → "Resultado: listo", código 0

python plugins/editor-videos/scripts/instalar.py --datos "./.datos-plugin"
python plugins/editor-videos/scripts/instalar.py --datos "./.datos-plugin"
# → la segunda vez: "Ya estaba instalado; no hay cambios"
```

En adelante, `PY` es el Python del venv:

- `./.datos-plugin/venv/bin/python` en macOS y Linux;
- `.\.datos-plugin\venv\Scripts\python.exe` en Windows.

## 2. Flujo completo con material de prueba (HU3–HU8)

```bash
PY -m editorvideo generar-prueba "Mis Videos/Proyecto Ñandú"
PY -m editorvideo analizar "Mis Videos/Proyecto Ñandú" --transcriptor simulado
PY -m editorvideo validar "Mis Videos/Proyecto Ñandú" plan-a.v1.json --perfil instagram_reel
PY -m editorvideo previsualizar "Mis Videos/Proyecto Ñandú" plan-a.v1.json
PY -m editorvideo seleccionar "Mis Videos/Proyecto Ñandú" plan-a.v1.json --perfil instagram_reel --modo-encuadre recortar
PY -m editorvideo renderizar "Mis Videos/Proyecto Ñandú"
```

> Si la carpeta ya tiene el material de prueba (por ejemplo, porque ya recorriste esta guía),
> `generar-prueba` se detiene con un error para no reemplazar archivos. Usa una carpeta nueva
> o agrega `--sobrescribir`.

**Resultado esperado**:

| Paso | Qué se ve |
|---|---|
| analizar | 3 análisis en `trabajo/analisis/`; corte de `escena.mp4` en ~4,0 s; `mudo.mp4` con `tiene_audio: false` |
| validar | `Plan válido` y un aviso por `escena.mp4` y `mudo.mp4`, que son horizontales en un perfil vertical |
| previsualizar | `salida/propuestas/plan-a.mp4`, 304x540, ~10,0 s, con subtítulos |
| renderizar | `salida/final/Proyecto Ñandú_instagram_reel_plan-a_v1.mp4`, 1080x1920, ~10,0 s, ~−14 LUFS |

Para comprobar a mano el video final:

```bash
ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt -show_entries format=duration -of json "<final>.mp4"
ffmpeg -i "<final>.mp4" -af ebur128 -f null - 2>&1 | grep "I:"
```

## 3. Casos negativos rápidos

| Acción | Esperado |
|---|---|
| `renderizar` otra vez, sin `--sobrescribir` | Error: ya existe; código 1; el archivo no cambia |
| Borrar `trabajo/seleccion.json` y ejecutar `renderizar` | Error: no hay selección guardada; código 1 |
| Editar el plan con `"hasta": 99` y ejecutar `validar` | Error que nombra `clips[0].hasta` y el clip; código 1 |
| `validar ... --perfil personalizado --ancho 1081 --alto 1920` | Error: el ancho debe ser par; código 1 |
| `verificar_entorno.py` con `PATH` sin ffmpeg | Comando de instalación del sistema; código ≠ 0; sin `Traceback` |

## 4. Plugin (HU9)

```bash
claude plugin validate plugins/editor-videos      # sin errores
claude --plugin-dir ./plugins/editor-videos       # aparece «editor-videos»
```

## 5. Pruebas automáticas

```bash
pytest plugins/editor-videos/tests                 # todo, excepto las pruebas «lento»
EDITORVIDEO_EQUIPO_REFERENCIA=1 pytest plugins/editor-videos/tests -m lento   # rendimiento, solo en el equipo de referencia
EDITORVIDEO_ENTREGA=1 pytest plugins/editor-videos/tests                      # antes de publicar: la validación del plugin no puede saltarse
```

La prueba `integracion/test_flujo_completo.py` repite la sección 2 en una sola prueba
(RNF-004).
