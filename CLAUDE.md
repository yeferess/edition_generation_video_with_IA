# editor-videos — contexto para Claude Code

Plugin para Claude (Cowork y Claude Code) que edita videos ya grabados a partir de una
solicitud en texto. El cliente final lo usa por chat en Windows o macOS.

## Leer primero
- `docs/plan-consolidado.md`: todas las decisiones de diseño.
- `.specify/memory/constitution.md`: reglas que no se negocian (manda sobre todo lo demás).
- `specs/<feature>/`: especificación, plan y tareas de la feature en curso.

## Reglas rápidas
- Trabajamos con SDD (Spec Kit). No implementar nada que no esté en `tasks.md` de la feature actual.
- Claude genera planes JSON; Python + FFmpeg los ejecutan. Nunca armar comandos de FFmpeg fuera del motor.
- Todo plan pasa por `python -m editorvideo validar` antes de previsualizar o renderizar.
- Sin `bin/` en `plugins/editor-videos/`. Rutas del plugin con `${CLAUDE_PLUGIN_ROOT}`; estado en `${CLAUDE_PLUGIN_DATA}`.
- Código, CLI, mensajes y documentación en español.
- Sin llaves de API en el código: solo variables de entorno.
- Rutas con `pathlib`; probar con espacios y acentos.

## Comandos útiles
- Pruebas: `pytest plugins/editor-videos/tests`
- Validar plugin: `claude plugin validate plugins/editor-videos`
- Probar el plugin en una sesión: `claude --plugin-dir ./plugins/editor-videos`
