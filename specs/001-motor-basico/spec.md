# Especificación de la feature: Motor básico de edición

**Rama de la feature**: `master` (sin rama propia; el directorio de la feature es `specs/001-motor-basico`)

**Creada**: 2026-12-05

**Estado**: Borrador

**Entrada**: Descripción del usuario: "Feature 1 "motor-basico". Usa docs/feature-01-motor-basico.md como fuente. Conserva las 9 historias de usuario, todos los criterios de aceptación con sus números exactos (±0,05 s, ±0,1 s, ±0,2 s, −14 LUFS, resoluciones), los requisitos no funcionales y la sección "fuera de alcance". Las preguntas abiertas del final márcalas como pendientes de clarificación. Todo en español."

**Fuente**: `docs/feature-01-motor-basico.md`

## Objetivo

Tener el núcleo que convierte un plan de edición válido en un video exportado para una
plataforma, de punta a punta y sin material real. Todo lo que hagan las features siguientes
(planificación por Claude, audio, estilo, memoria, Hyperframes) se apoya en esto.

### Usuarios

- **Cliente final**: usa el plugin desde la app de Claude; nunca ve la CLI.
- **Claude (vía skills)**: llama a la CLI del motor.
- **Desarrollador**: ejecuta la CLI y las pruebas directamente.

En esta feature el plan JSON se escribe a mano o viene de un ejemplo; la generación por
Claude es la feature 2.

## Clarifications

### Session 2026-12-07

- Q: ¿Un mismo plan puede mezclar clips verticales y horizontales? → A: Sí. Cada clip se
  adapta al perfil; si su orientación no coincide con la del perfil, se avisa al usuario que
  se va a ajustar y se rellena el espacio sobrante (video completo sobre fondo desenfocado).
- Q: ¿Cómo se llama el archivo del video final? → A: `<proyecto>_<perfil>_<plan>_v<n>.mp4`,
  donde `<n>` es la versión del plan (1 si el plan no tiene versión).
- Q: ¿Qué estilo de subtítulos se usa por defecto sin configuración de la empresa? → A: letra
  sin serifa en negrita, blanca con borde negro, centrada, a ~70 % de la altura del cuadro,
  tamaño ~5 % de la altura del video, una frase a la vez.
- Q: ¿Cuánto puede tardar como máximo el render final por minuto de video en un equipo normal?
  → A: ≤ 2 minutos por minuto de video en un portátil de 4 núcleos, 8 GB de RAM, sin tarjeta
  gráfica dedicada.
- Q: ¿Cuánto más rápida que el render final debe ser la previsualización? → A: como máximo
  1/3 del tiempo del render final del mismo plan.

## Escenarios de usuario y pruebas *(obligatorio)*

### Historia de usuario 1 - Verificar el entorno (Prioridad: P2)

Como cliente, quiero saber si a mi computador le falta algo y cómo instalarlo, para no
quedarme atascado con errores técnicos.

**Por qué esta prioridad**: evita que el cliente quede bloqueado por errores técnicos, pero el
flujo principal (proyecto → validar → render) puede demostrarse en un equipo ya preparado.

**Prueba independiente**: ejecutar la verificación en un equipo completo y en uno sin ffmpeg, y
comprobar el mensaje y el código de salida en cada caso.

**Escenarios de aceptación**:

1. **Dado** un equipo con Python ≥ 3.10, ffmpeg y ffprobe, **cuando** ejecuto la verificación,
   **entonces** informa "listo" y termina con código 0.
2. **Dado** que falta ffmpeg, **cuando** ejecuto la verificación, **entonces** indica qué falta y
   el comando exacto para instalarlo según el sistema (Windows/winget, macOS/Homebrew,
   Linux/apt), termina con código distinto de 0 y no muestra trazas de Python.
3. **Dado** un equipo sin ninguna dependencia de Python instalada (solo la biblioteca estándar),
   **cuando** ejecuto la verificación, **entonces** funciona igual.
4. **Dado** cualquier resultado de la verificación, **cuando** se muestra, **entonces** todos los
   mensajes están en español.

---

### Historia de usuario 2 - Instalar dependencias (Prioridad: P3)

Como cliente, quiero que las dependencias de Python se instalen solas en un lugar que no
interfiera con mi sistema.

**Por qué esta prioridad**: es necesaria para el cliente final, pero las demás historias pueden
probarse en un entorno de desarrollo ya preparado.

**Prueba independiente**: ejecutar la instalación dos veces seguidas y comprobar el entorno
creado en la carpeta de datos del plugin.

**Escenarios de aceptación**:

1. **Cuando** ejecuto la instalación, **entonces** se crea un entorno virtual en la carpeta de
   datos del plugin y se instalan las dependencias base.
2. **Dado** que la instalación ya se ejecutó, **cuando** la ejecuto otra vez, **entonces** no se
   rompe nada ni se reinstala lo que ya está (idempotente).
3. **Dado** que no pido los extras pesados (transcripción local), **cuando** ejecuto la
   instalación, **entonces** no se instalan; solo se instalan si se piden.

---

### Historia de usuario 3 - Crear un proyecto (Prioridad: P1)

Como cliente, quiero una carpeta de proyecto ordenada donde poner mi material.

**Por qué esta prioridad**: todo el flujo lee y escribe dentro de la carpeta del proyecto; sin
ella no hay nada que analizar, validar ni renderizar.

**Prueba independiente**: crear un proyecto en una ruta con espacios y acentos y comprobar la
estructura de carpetas; repetir sobre el mismo proyecto con archivos dentro.

**Escenarios de aceptación**:

1. **Cuando** creo un proyecto en una ruta, **entonces** existen `entrada/` (con `originales/`,
   `referencias/`, `ejemplos/buenos/`, `ejemplos/malos/` y `solicitud.txt`), `trabajo/` y
   `salida/` (con `propuestas/` y `final/`).
2. **Dado** un proyecto existente con archivos, **cuando** creo el proyecto sobre él,
   **entonces** no se borra ni se sobrescribe ningún archivo.
3. **Dada** una ruta con espacios y acentos, **cuando** creo el proyecto, **entonces** funciona
   igual que en una ruta simple.

---

### Historia de usuario 4 - Material de prueba (Prioridad: P1)

Como desarrollador, quiero generar material sintético para probar todo el flujo sin videos reales.

**Por qué esta prioridad**: sin material sintético no se puede probar ninguna otra historia de
forma automática ni reproducible (constitución, principio XII).

**Prueba independiente**: ejecutar el generador dos veces y comparar los resultados; comprobar
que el plan de ejemplo pasa la validación.

**Escenarios de aceptación**:

1. **Cuando** ejecuto el generador de prueba, **entonces** se crea un proyecto con:
   - al menos 2 clips de video con audio (tono), uno de ellos con **un cambio de escena en un
     instante conocido** (p. ej. `testsrc` y luego `smptebars`);
   - un `solicitud.txt` de ejemplo;
   - un plan de ejemplo válido en `trabajo/planes/`.
2. **Dado** que ejecuto el generador varias veces, **cuando** comparo los resultados,
   **entonces** son idénticos en cada ejecución (parámetros fijos).

---

### Historia de usuario 5 - Analizar el material (Prioridad: P2)

Como Claude, necesito un análisis por clip (duración, transcripción, escenas) para poder
proponer ediciones.

**Por qué esta prioridad**: es la base de la planificación por Claude (feature 2), pero en esta
feature el plan se escribe a mano, así que el render no depende del análisis.

**Prueba independiente**: analizar el proyecto de prueba con el proveedor `simulado` y comparar
duración, cortes y transcripción con los valores conocidos del material sintético.

**Escenarios de aceptación**:

1. **Cuando** analizo un proyecto, **entonces** existe un JSON de análisis por cada clip de
   `entrada/originales/`, válido contra su esquema.
2. **Dado** un clip analizado, **cuando** comparo la duración reportada con ffprobe,
   **entonces** coincide (±0,05 s).
3. **Dado** el clip con cambio de escena conocido, **cuando** lo analizo, **entonces** se detecta
   un corte a ±0,2 s del instante real.
4. **Dado** que el proveedor de transcripción se elige por configuración, **cuando** uso el
   proveedor `simulado`, **entonces** la transcripción es fija y conocida.
5. **Dado** un clip sin audio, **cuando** lo analizo, **entonces** se analiza sin error
   (transcripción vacía, `tiene_audio: false`).
6. **Dado** un clip ya analizado que no cambió, **cuando** re-analizo, **entonces** no se repite
   el trabajo.

---

### Historia de usuario 6 - Validar un plan (Prioridad: P1)

Como sistema, quiero rechazar planes imposibles antes de gastar tiempo renderizando.

**Por qué esta prioridad**: ningún plan puede previsualizarse ni renderizarse sin validación
(constitución, principio II).

**Prueba independiente**: validar el plan de ejemplo y una variante inválida por cada regla, y
comprobar código de salida, mensaje y que el archivo del plan no cambió.

**Escenarios de aceptación**:

1. **Dado** un plan válido, **cuando** lo valido, **entonces** pasa con código 0.
2. **Dado** un plan inválido, **cuando** lo valido, **entonces** se rechaza con un mensaje en
   español que nombra el campo y el clip, en cada uno de estos casos:
   - el archivo de un clip no existe;
   - `hasta <= desde`;
   - `hasta` supera la duración del clip;
   - el perfil de exportación no existe;
   - un tamaño personalizado tiene ancho o alto impar o ≤ 0.
3. **Dado** cualquier plan, **cuando** lo valido, **entonces** la validación no modifica el plan.

---

### Historia de usuario 7 - Previsualizar un plan (Prioridad: P2)

Como cliente, quiero ver rápido cómo queda cada propuesta antes de elegir.

**Por qué esta prioridad**: mejora la decisión del cliente, pero el video final (HU8) ya entrega
valor sin previsualización.

**Prueba independiente**: previsualizar el plan de ejemplo y medir resolución, duración y
tiempo frente al render final del mismo plan.

**Escenarios de aceptación**:

1. **Dado** un plan válido, **cuando** lo previsualizo, **entonces** se crea
   `salida/propuestas/plan-<id>.mp4` en baja resolución (lado corto ≤ 540 px).
2. **Dada** la previsualización creada, **cuando** mido su duración, **entonces** es la suma de
   los clips del plan (±0,1 s).
3. **Dado** un plan que activa subtítulos, **cuando** lo previsualizo, **entonces** la
   previsualización los incluye.
4. **Dado** el mismo plan, **cuando** comparo el tiempo de previsualización con el del render
   final, **entonces** la previsualización tarda bastante menos: como máximo 1/3 del tiempo del
   render final.

---

### Historia de usuario 8 - Renderizar el video final (Prioridad: P1)

Como cliente, quiero el video final listo para subir a la plataforma que elegí.

**Por qué esta prioridad**: es el resultado que el cliente recibe; sin él la feature no entrega
valor.

**Prueba independiente**: renderizar el plan de ejemplo con cada perfil y comprobar dimensiones,
códecs, duración, encuadre, subtítulos y volumen del archivo resultante.

**Escenarios de aceptación**:

1. **Dado** un plan válido y una selección con perfil `instagram_reel`, **cuando** renderizo,
   **entonces** obtengo en `salida/final/` un MP4 de exactamente 1080x1920, H.264 + AAC,
   `yuv420p`, listo para reproducción progresiva.
2. **Dado** el mismo plan con los perfiles `instagram_carrusel` (1080x1350), `tiktok`
   (1080x1920) y `personalizado`, **cuando** renderizo, **entonces** se cumplen las mismas
   condiciones con las dimensiones de cada perfil.
3. **Dado** un render final, **cuando** mido su duración, **entonces** es la suma de los clips
   (±0,1 s).
4. **Dado** `modo_encuadre: recortar`, **cuando** renderizo, **entonces** el video llena el
   cuadro; **dado** `rellenar`, **entonces** aparece el video completo sobre fondo desenfocado.
5. **Dado** un plan con subtítulos activados, **cuando** renderizo, **entonces** el texto queda
   incrustado en la imagen.
6. **Dado** un render final, **cuando** mido el volumen integrado, **entonces** queda en el
   objetivo configurado (predeterminado −14 LUFS, ±1).
7. **Dado** que no hay selección guardada, **cuando** intento renderizar, **entonces** el render
   se niega y explica qué falta.
8. **Dado** que ya existe un video final con el mismo nombre, **cuando** renderizo, **entonces**
   no se sobrescribe sin confirmación explícita (bandera).
9. **Dado** material en rutas con espacios y acentos, **cuando** renderizo en Windows y en macOS,
   **entonces** funciona igual.

---

### Historia de usuario 9 - Esqueleto del plugin (Prioridad: P2)

Como desarrollador, quiero que el plugin sea instalable desde el primer día.

**Por qué esta prioridad**: la constitución (principio V) exige que el plugin valide en cada
entrega, pero el motor se puede probar sin cargar el plugin.

**Prueba independiente**: validar el plugin, comprobar su estructura y cargarlo en una sesión.

**Escenarios de aceptación**:

1. **Cuando** ejecuto `claude plugin validate plugins/editor-videos`, **entonces** pasa sin
   errores.
2. **Dado** el plugin, **cuando** reviso su estructura, **entonces** no existe directorio `bin/`.
3. **Cuando** cargo el plugin con `claude --plugin-dir`, **entonces** aparece con su nombre
   `editor-videos`.
4. **Cuando** leo el README, **entonces** explica la instalación y un ejemplo de uso con el
   material de prueba.

---

### Casos límite

- Un clip sin audio se analiza sin error y produce transcripción vacía con `tiene_audio: false`
  (HU5).
- Re-analizar un clip que no cambió no repite el trabajo (HU5).
- Crear un proyecto sobre uno existente no borra ni sobrescribe archivos (HU3).
- Rutas con espacios y acentos (p. ej. `Mis Videos/Entrevista Ñandú.mp4`) en la creación del
  proyecto y en el render (HU3, HU8).
- Renderizar sin selección guardada: el render se niega y explica qué falta (HU8).
- Ya existe un video final con el mismo nombre: no se sobrescribe sin confirmación explícita
  (HU8).
- No hay ningún proveedor de transcripción disponible: el flujo continúa sin transcripción ni
  subtítulos y se avisa al usuario en español (constitución, principio III).
- Falta ffmpeg o ffprobe: mensaje claro con el comando de instalación, sin trazas (HU1, RNF-002).
- Clips verticales y horizontales mezclados en un mismo plan: se aceptan; cada clip cuya
  orientación no coincide con el perfil se rellena (video completo sobre fondo desenfocado) y se
  avisa al usuario (FR-021).

## Requisitos *(obligatorio)*

### Requisitos funcionales

**Verificación del entorno (HU1)**

- **FR-001**: El sistema DEBE comprobar la presencia de Python ≥ 3.10, ffmpeg y ffprobe e
  informar "listo" con código de salida 0 cuando todo está presente.
- **FR-002**: Si falta un componente, el sistema DEBE indicar qué falta y el comando exacto
  para instalarlo según el sistema (Windows/winget, macOS/Homebrew, Linux/apt), terminar con
  código distinto de 0 y no mostrar trazas de Python.
- **FR-003**: La verificación DEBE funcionar usando solo la biblioteca estándar de Python, sin
  dependencias instaladas.

**Instalación (HU2)**

- **FR-004**: La instalación DEBE crear un entorno virtual en la carpeta de datos del plugin e
  instalar las dependencias base.
- **FR-005**: La instalación DEBE ser idempotente: repetirla no rompe nada ni reinstala lo que
  ya está.
- **FR-006**: Los extras pesados (transcripción local) DEBEN instalarse solo si se piden.

**Proyecto (HU3)**

- **FR-007**: Crear un proyecto DEBE producir `entrada/` (con `originales/`, `referencias/`,
  `ejemplos/buenos/`, `ejemplos/malos/` y `solicitud.txt`), `trabajo/` y `salida/` (con
  `propuestas/` y `final/`).
- **FR-008**: Crear un proyecto sobre uno existente NO DEBE borrar ni sobrescribir archivos.

**Material de prueba (HU4)**

- **FR-009**: El generador DEBE crear un proyecto con al menos 2 clips de video con audio
  (tono), uno de ellos con un cambio de escena en un instante conocido, un `solicitud.txt` de
  ejemplo y un plan de ejemplo válido en `trabajo/planes/`.
- **FR-010**: El generador DEBE producir un resultado idéntico en cada ejecución (parámetros
  fijos).

**Análisis (HU5)**

- **FR-011**: El análisis DEBE producir un JSON por cada clip de `entrada/originales/`, válido
  contra su esquema, con duración, transcripción y escenas.
- **FR-012**: La duración reportada DEBE coincidir con ffprobe (±0,05 s).
- **FR-013**: La detección de escenas DEBE encontrar el corte del clip de prueba a ±0,2 s del
  instante real.
- **FR-014**: El proveedor de transcripción DEBE elegirse por configuración; con el proveedor
  `simulado` la transcripción DEBE ser fija y conocida.
- **FR-015**: Un clip sin audio DEBE analizarse sin error (transcripción vacía,
  `tiene_audio: false`).
- **FR-016**: Re-analizar un clip que no cambió NO DEBE repetir el trabajo.

**Validación (HU6)**

- **FR-017**: Un plan válido DEBE pasar la validación con código 0.
- **FR-018**: La validación DEBE rechazar el plan, con un mensaje en español que nombra el campo
  y el clip, cuando: el archivo de un clip no existe; `hasta <= desde`; `hasta` supera la
  duración del clip; el perfil de exportación no existe; un tamaño personalizado tiene ancho o
  alto impar o ≤ 0.
- **FR-019**: La validación NO DEBE modificar el plan.

**Previsualización (HU7)**

- **FR-020**: La previsualización de un plan válido DEBE crear
  `salida/propuestas/plan-<id>.mp4` con lado corto ≤ 540 px, duración igual a la suma de los
  clips (±0,1 s), con subtítulos si el plan los activa, y tardar como máximo 1/3 del tiempo
  del render final del mismo plan.

**Render final (HU8)**

- **FR-021**: Un plan PUEDE mezclar clips verticales y horizontales; el render DEBE encuadrar
  cada clip al perfil elegido. Si la orientación de un clip no coincide con la del perfil, el
  sistema DEBE avisar al usuario en español que ese clip se va a ajustar, y DEBE adaptarlo
  rellenando el espacio sobrante (video completo sobre fondo desenfocado), sin rechazar el plan.
- **FR-022**: El render DEBE producir en `salida/final/` un MP4 H.264 + AAC, `yuv420p`, listo
  para reproducción progresiva, con dimensiones exactas por perfil: `instagram_reel` 1080x1920,
  `instagram_carrusel` 1080x1350, `tiktok` 1080x1920 y `personalizado` con el tamaño indicado.
- **FR-023**: El archivo final DEBE llamarse `<proyecto>_<perfil>_<plan>_v<n>.mp4` (p. ej.
  `entrevista_tiktok_plan-2_v1.mp4`), donde `<n>` es la versión del plan (1 si el plan no tiene
  versión). Dos renders chocan (FR-029) solo si coinciden proyecto, perfil, plan y versión.
- **FR-024**: La duración del video final DEBE ser la suma de los clips (±0,1 s).
- **FR-025**: Con `modo_encuadre: recortar` el video DEBE llenar el cuadro; con `rellenar` DEBE
  aparecer el video completo sobre fondo desenfocado.
- **FR-026**: Con subtítulos activados, el texto DEBE quedar incrustado en la imagen, tanto en
  la previsualización como en el render final. Mientras la empresa no configure su estilo, se
  usa el predeterminado: letra sin serifa en negrita, blanca con borde negro, centrada
  horizontalmente con el texto a ~70 % de la altura del cuadro (por encima de la interfaz de
  Reels/TikTok), tamaño ~5 % de la altura del video y una frase a la vez.
- **FR-027**: El volumen integrado DEBE quedar en el objetivo configurado (predeterminado
  −14 LUFS, ±1).
- **FR-028**: Sin selección guardada, el render DEBE negarse y explicar qué falta.
- **FR-029**: Si ya existe un video final con el mismo nombre, el render NO DEBE sobrescribirlo
  sin confirmación explícita (bandera).
- **FR-030**: El render DEBE funcionar con material en rutas con espacios y acentos, en Windows
  y macOS.
- **FR-031**: En un equipo de referencia (portátil de 4 núcleos, 8 GB de RAM, sin tarjeta
  gráfica dedicada), el render final DEBE tardar como máximo 2 minutos por cada minuto de video,
  incluso con fondo desenfocado y subtítulos.

**Plugin (HU9)**

- **FR-032**: `claude plugin validate plugins/editor-videos` DEBE pasar sin errores.
- **FR-033**: El plugin NO DEBE tener directorio `bin/`.
- **FR-034**: Cargado con `claude --plugin-dir`, el plugin DEBE aparecer con su nombre
  `editor-videos`.
- **FR-035**: El README DEBE explicar la instalación y un ejemplo de uso con el material de
  prueba.

### Requisitos no funcionales

- **RNF-001**: La CLI DEBE responder a `--help` en español para cada subcomando.
- **RNF-002**: Los errores esperables (archivo faltante, FFmpeg ausente, plan inválido) DEBEN
  mostrarse como mensajes claros, sin trazas.
- **RNF-003**: Cada subcomando DEBE escribir solo dentro de la carpeta del proyecto o de la
  carpeta de datos del plugin.
- **RNF-004**: El flujo completo de prueba (generar → analizar con `simulado` → validar →
  previsualizar → renderizar) DEBE correr en una sola prueba automática.

### Entidades clave

- **Proyecto**: carpeta de trabajo del cliente con `entrada/`, `trabajo/` y `salida/`; contiene
  todo el material y los resultados.
- **Clip**: archivo de video original en `entrada/originales/`; puede tener o no audio.
- **Análisis de clip**: resultado por clip con duración, escenas detectadas, transcripción y
  `tiene_audio`; se reutiliza si el clip no cambió.
- **Plan de edición**: documento JSON con los tramos de clips (`desde`, `hasta`), perfil,
  `modo_encuadre` y subtítulos; tiene un `id`.
- **Perfil de exportación**: destino del video (`instagram_reel`, `instagram_carrusel`,
  `tiktok`, `personalizado`) con dimensiones y formato.
- **Selección**: elección explícita de plan y perfil que habilita el render final.
- **Video de propuesta**: previsualización de baja resolución de un plan en
  `salida/propuestas/`.
- **Video final**: resultado listo para publicar en `salida/final/`.
- **Configuración de transcripción**: define qué proveedor de transcripción se usa (incluido
  `simulado`).

## Criterios de éxito *(obligatorio)*

### Resultados medibles

- **SC-001**: El flujo completo (generar → analizar → validar → previsualizar → renderizar)
  sobre material sintético termina con éxito en una sola ejecución automática, sin material
  real.
- **SC-002**: El 100 % de los 5 tipos de plan inválido de HU6 se rechaza antes de renderizar,
  con un mensaje en español que nombra el campo y el clip.
- **SC-003**: El 100 % de los videos finales tiene las dimensiones exactas de su perfil, una
  duración igual a la suma de los clips (±0,1 s) y un volumen integrado en el objetivo
  (−14 LUFS, ±1).
- **SC-004**: Las duraciones de análisis coinciden con la medición de referencia (±0,05 s) y el
  corte conocido se detecta a ±0,2 s.
- **SC-005**: Un cliente sin ffmpeg recibe el comando exacto para instalarlo en su sistema, sin
  ver ninguna traza técnica.
- **SC-006**: La previsualización de un plan tarda como máximo 1/3 del tiempo de su render final.
- **SC-007**: Ninguna operación borra ni sobrescribe archivos del cliente sin confirmación
  explícita.
- **SC-008**: En el equipo de referencia, un video final de 1 minuto está listo en 2 minutos o
  menos (FR-031).

## Fuera de alcance

- Generación de planes por Claude, `/editar` y skills (feature 2).
- Música, efectos, ducking y tempo (feature 3).
- Referencias, ejemplos, extraer-estilo, URLs y revisor (feature 4).
- Memoria y comandos de sesión (feature 5).
- Hyperframes y gráficos animados (feature 6).

## Supuestos

- En esta feature el plan JSON se escribe a mano o viene de un ejemplo; la generación por
  Claude es la feature 2.
- El cliente final nunca ve la CLI; la usan Claude (vía skills) y el desarrollador.
- Las pruebas automáticas usan el proveedor de transcripción `simulado`, porque el material
  sintético no tiene voz.
- Los perfiles disponibles son `instagram_reel`, `instagram_carrusel`, `tiktok` y
  `personalizado`.
- La "selección" que habilita el render se guarda en el proyecto; en esta feature puede crearse
  a mano, porque la elección por chat llega con la feature 2.
- Los nombres técnicos que aparecen en los criterios (H.264, AAC, `yuv420p`, LUFS, ffprobe,
  `claude plugin validate`) se conservan literalmente de la fuente porque son requisitos de
  salida verificables, no decisiones de diseño.
