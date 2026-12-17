## Instalación

### Requisitos
- Python 3.10 o superior
- FFmpeg (incluye ffprobe)
  - Windows: `winget install Gyan.FFmpeg`
  - macOS: `brew install ffmpeg`

### En Cowork (app de Claude)
1. Descarga el plugin en formato zip.
2. En Claude, ve a Personalizar → Plugins → Subir plugin y selecciona el zip.
3. Ejecuta `/editor-videos:editar`. La primera vez verifica tu equipo y te dice si falta algo.

### En Claude Code #AUN NO DISPONIBLE
```bash
# claude plugin marketplace add <usuario>/<repositorio>
# claude plugin install editor-videos@<marketplace>
```