# Feature 1 — Motor básico de edición

> Insumo para `/speckit.specify`. Describe QUÉ y POR QUÉ; el CÓMO está en
> `plan-consolidado.md` (secciones 4–8) y va en `/speckit.plan`.

## Objetivo

Tener el núcleo que convierte un plan de edición válido en un video exportado para una
plataforma, de punta a punta y sin material real. Todo lo que hagan las features siguientes
(planificación por Claude, audio, estilo, memoria, Hyperframes) se apoya en esto.

## Usuarios

- **Cliente final**: usa el plugin desde la app de Claude; nunca ve la CLI.
- **Claude (vía skills)**: llama a la CLI del motor.
- **Desarrollador**: ejecuta la CLI y las pruebas directamente.

En esta feature el plan JSON se escribe a mano o viene de un ejemplo; la generación por
Claude es la feature 2.

## Historias de usuario y criterios de aceptación

### HU1 — Verificar el entorno
Como cliente, quiero saber si a mi computador le falta algo y cómo instalarlo, para no
quedarme atascado con errores técnicos.

- **Dado** un equipo con Python ≥ 3.10, ffmpeg y ffprobe, **cuando** ejecuto la
  verificación, **entonces** informa "listo" y termina con código 0.
- **Dado** que falta ffmpeg, **cuando** ejecuto la verificación, **entonces** indica qué
  falta y el comando exacto para instalarlo según el sistema (Windows/winget,
  macOS/Homebrew, Linux/apt), termina con código distinto de 0 y no muestra trazas de Python.
- La verificación funciona sin haber instalado ninguna dependencia de Python (solo stdlib).
- Todos los mensajes están en español.

### HU2 — Instalar dependencias
Como cliente, quiero que las dependencias de Python se instalen solas en un lugar que no
interfiera con mi sistema.

- **Cuando** ejecuto la instalación, **entonces** se crea un entorno virtual en la carpeta de
  datos del plugin y se instalan las dependencias base.
- Ejecutarla dos veces no rompe nada ni reinstala lo que ya está (idempotente).
- Los extras pesados (transcripción local) se instalan solo si se piden.

### HU3 — Crear un proyecto
Como cliente, quiero una carpeta de proyecto ordenada donde poner mi material.

- **Cuando** creo un proyecto en una ruta, **entonces** existen `entrada/` (con `originales/`,
  `referencias/`, `ejemplos/buenos/`, `ejemplos/malos/` y `solicitud.txt`), `trabajo/` y
  `salida/` (con `propuestas/` y `final/`).
- Crear el proyecto sobre uno existente no borra ni sobrescribe archivos.
- Funciona en rutas con espacios y acentos.

### HU4 — Material de prueba
Como desarrollador, quiero generar material sintético para probar todo el flujo sin videos reales.

- **Cuando** ejecuto el generador de prueba, **entonces** se crea un proyecto con:
  - al menos 2 clips de video con audio (tono), uno de ellos con **un cambio de escena en un
    instante conocido** (p. ej. `testsrc` y luego `smptebars`);
  - un `solicitud.txt` de ejemplo;
  - un plan de ejemplo válido en `trabajo/planes/`.
- El resultado es idéntico en cada ejecución (parámetros fijos).

### HU5 — Analizar el material
Como Claude, necesito un análisis por clip (duración, transcripción, escenas) para poder
proponer ediciones.

- **Cuando** analizo un proyecto, **entonces** existe un JSON de análisis por cada clip de
  `entrada/originales/`, válido contra su esquema.
- La duración reportada coincide con ffprobe (±0,05 s).
- En el clip con cambio de escena conocido, se detecta un corte a ±0,2 s del instante real.
- El proveedor de transcripción se elige por configuración; con el proveedor `simulado`
  la transcripción es fija y conocida.
- Un clip sin audio se analiza sin error (transcripción vacía, `tiene_audio: false`).
- Re-analizar no repite trabajo si el clip no cambió.

### HU6 — Validar un plan
Como sistema, quiero rechazar planes imposibles antes de gastar tiempo renderizando.

- Un plan válido pasa con código 0.
- Se rechaza, con mensaje en español que nombra el campo y el clip, cuando:
  - el archivo de un clip no existe;
  - `hasta <= desde`;
  - `hasta` supera la duración del clip;
  - el perfil de exportación no existe;
  - un tamaño personalizado tiene ancho o alto impar o ≤ 0.
- La validación no modifica el plan.

### HU7 — Previsualizar un plan
Como cliente, quiero ver rápido cómo queda cada propuesta antes de elegir.

- **Cuando** previsualizo un plan válido, **entonces** se crea
  `salida/propuestas/plan-<id>.mp4` en baja resolución (lado corto ≤ 540 px).
- Su duración es la suma de los clips del plan (±0,1 s).
- Incluye subtítulos si el plan los activa.
- Tarda bastante menos que el render final del mismo plan.

### HU8 — Renderizar el video final
Como cliente, quiero el video final listo para subir a la plataforma que elegí.

- **Dado** un plan válido y una selección con perfil `instagram_reel`, **cuando** renderizo,
  **entonces** obtengo en `salida/final/` un MP4 de exactamente 1080x1920, H.264 + AAC,
  `yuv420p`, listo para reproducción progresiva.
- Igual para `instagram_carrusel` (1080x1350), `tiktok` (1080x1920) y `personalizado`.
- La duración es la suma de los clips (±0,1 s).
- Con `modo_encuadre: recortar` el video llena el cuadro; con `rellenar` aparece el video
  completo sobre fondo desenfocado.
- Con subtítulos activados, el texto queda incrustado en la imagen.
- El volumen integrado queda en el objetivo configurado (predeterminado −14 LUFS, ±1).
- Sin selección guardada, el render se niega y explica qué falta.
- Si ya existe un video final con el mismo nombre, no se sobrescribe sin confirmación
  explícita (bandera).
- Funciona con material en rutas con espacios y acentos, en Windows y macOS.

### HU9 — Esqueleto del plugin
Como desarrollador, quiero que el plugin sea instalable desde el primer día.

- `claude plugin validate plugins/editor-videos` pasa sin errores.
- No existe directorio `bin/` en el plugin.
- Cargado con `claude --plugin-dir`, el plugin aparece con su nombre `editor-videos`.
- El README explica instalación y un ejemplo de uso con el material de prueba.

## Requisitos no funcionales

- La CLI responde a `--help` en español para cada subcomando.
- Los errores esperables (archivo faltante, FFmpeg ausente, plan inválido) se muestran como
  mensajes claros, sin trazas.
- Cada subcomando escribe solo dentro de la carpeta del proyecto o de la carpeta de datos del plugin.
- El flujo completo de prueba (generar → analizar con `simulado` → validar → previsualizar →
  renderizar) corre en una sola prueba automática.

## Fuera de alcance de esta feature

- Generación de planes por Claude, `/editar` y skills (feature 2).
- Música, efectos, ducking y tempo (feature 3).
- Referencias, ejemplos, extraer-estilo, URLs y revisor (feature 4).
- Memoria y comandos de sesión (feature 5).
- Hyperframes y gráficos animados (feature 6).

## Preguntas abiertas para `/speckit.clarify`

1. ¿Nombre del archivo final? (propuesta: `<proyecto>_<perfil>_<plan>.mp4`)
2. ¿Estilo de subtítulos predeterminado (fuente, tamaño, posición) antes de que exista `empresa.yaml`?
3. ¿Se acepta material vertical y horizontal mezclado en un mismo plan? (propuesta: sí; cada clip se encuadra al perfil)
4. ¿Velocidad mínima aceptable del render final por minuto de video en un equipo normal?
