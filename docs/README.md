# Cómo usar este paquete de traspaso en Claude Code

## Archivos

| Archivo | Para qué | Dónde ponerlo en el repo |
|---|---|---|
| `plan-consolidado.md` | Todas las decisiones de diseño | `docs/` |
| `constitucion-borrador.md` | Base para `/speckit.constitution` | `docs/` |
| `feature-01-motor-basico.md` | Base para `/speckit.specify` de la feature 1 | `docs/` |
| `CLAUDE.md` | Contexto que Claude Code carga en cada sesión | raíz del repo |
| `README.md` | Esta guía | `docs/` |

## Pasos

### 0. Preparar el repo (terminal)
```bash
cd editor-videos-repo
git init
mkdir -p docs
# copia aquí los archivos del paquete; CLAUDE.md va en la raíz
uvx --from git+https://github.com/github/spec-kit.git specify init --here --ai claude
```
Si Spec Kit crea o pide un `CLAUDE.md`, combina su contenido con el de este paquete.

Abre Claude Code en la carpeta: `claude`

> Los nombres exactos de los comandos pueden variar según la versión de Spec Kit
> (`/speckit.constitution` o `/constitution`). Usa los que aparezcan al escribir `/`.

### 2. Constitución (ya creada)
La constitución oficial está en `.specify/memory/constitution.md` y tiene 13 principios.
Para cambiarla, usa `/speckit-constitution` con el cambio que quieras.

### 2. Especificación de la feature 1
```
/speckit.specify Feature 1 "motor-basico". Usa docs/feature-01-motor-basico.md como fuente: conserva todas las historias de usuario, criterios de aceptación y lo que queda fuera de alcance. Todo en español.
```

### 3. Clarificar
```
/speckit.clarify
```
Responde las preguntas abiertas (están al final de la spec de la feature 1).

### 4. Plan técnico
```
/speckit.plan Usa docs/plan-consolidado.md, secciones 3 a 8 y 14 a 17. Stack: Python ≥ 3.10, Pydantic v2, PyYAML, argparse, pytest, FFmpeg por subprocess. Estructura de repo de la sección 4. Genera data-model.md desde la sección 6 y contratos para cada subcomando de la CLI.
```

### 5. Tareas, análisis e implementación
```
/speckit.tasks
/speckit.analyze
/speckit.implement
```
Pide que las pruebas se escriban antes de cada implementación.

### 6. Probar el plugin
```bash
pytest plugins/editor-videos/tests
claude plugin validate plugins/editor-videos
claude --plugin-dir ./plugins/editor-videos
```

### 7. Features siguientes
Repite los pasos 2 a 6 para cada feature de la sección 16 de `plan-consolidado.md`.
Para cada una puedes pedir en el chat de planificación (proyecto "Agents") que te prepare su
archivo `feature-0X-*.md`, o hacerlo directamente con `/speckit.specify` citando la sección
correspondiente del plan.

### 8. Prueba en Cowork (al cerrar la feature 2 como mínimo)
Comprime `plugins/editor-videos/` en un zip y súbelo en Claude → Personalizar → Plugins →
Subir plugin. Ejecuta `/editor-videos:editar` con el material de prueba.
