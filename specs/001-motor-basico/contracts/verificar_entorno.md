# Contrato: `scripts/verificar_entorno.py` (HU1)

```text
python verificar_entorno.py [--datos DIR]
```

- Usa solo la biblioteca estándar y funciona sin el venv (FR-003).
- **`--datos DIR`**: además informa si el venv y el extra `[local]` están instalados en
  `DIR`. Es solo información: no cambia el resultado.
- Nunca instala nada.

| Situación | stdout / stderr | Código |
|---|---|---|
| Python ≥ 3.10, ffmpeg y ffprobe presentes | `Python 3.x: correcto` / `ffmpeg: correcto` / `ffprobe: correcto` / `ffmpeg con subtítulos: correcto` / `Resultado: listo` | 0 |
| Falta ffmpeg o ffprobe | `Falta ffmpeg. Para instalarlo ejecuta: winget install Gyan.FFmpeg` (Windows), `brew install ffmpeg-full && brew link --force --overwrite ffmpeg-full` (macOS) o `sudo apt install ffmpeg` (Linux) / `Resultado: faltan componentes` | 1 |
| ffmpeg sin el filtro `subtitles` (sin libass; p. ej. el `ffmpeg` básico de Homebrew) | `Tu ffmpeg no puede incrustar subtítulos (le falta el filtro «subtitles», que viene con libass). Para instalar la versión completa ejecuta: …` / `Resultado: faltan componentes` | 1 |
| Python < 3.10 | `Se necesita Python 3.10 o superior; tienes 3.x.` y cómo instalarlo según el sistema | 1 |

**Pruebas**:

- Con un `PATH` sin ffmpeg, la salida contiene el comando de instalación del sistema actual,
  el código es distinto de 0 y no aparece `Traceback`.
- Ejecutado con `python -I`, sin paquetes de terceros, funciona igual.
