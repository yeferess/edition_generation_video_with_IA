# Contrato: `scripts/instalar.py` (HU2)

```text
python instalar.py [--datos DIR] [--extras local]
```

- **`--datos`**: si no se pasa, se usa la variable de entorno `CLAUDE_PLUGIN_DATA`. Si
  tampoco existe, se muestra un error en español y sale con 1.
- Usa solo la biblioteca estándar.

| Situación | Efecto | Salida | Código |
|---|---|---|---|
| Primera vez | Crea `DIR/venv` e instala el paquete `motor/` con sus dependencias base, sin caché de pip (`--no-cache-dir`). Escribe `DIR/instalacion.json` con `{hash_pyproject, extras}` | `Entorno instalado en DIR` | 0 |
| Repetida sin cambios | Ninguno: no reinstala (FR-005) | `Ya estaba instalado; no hay cambios` | 0 |
| `--extras local` | Instala además faster-whisper | `Extra «local» instalado` | 0 |
| Sin `--extras` | No instala faster-whisper (FR-006) | | 0 |
| Falla pip o no hay red | El venv queda como estaba | `Error: no se pudieron instalar las dependencias: <motivo>` | 1 |

**Pruebas**:

- Con `PIP_CACHE_DIR` apuntando a una carpeta vacía, esa carpeta sigue vacía después de instalar:
  no se escribe nada fuera de `DIR` (RNF-003).
- Dos ejecuciones seguidas: la segunda no ejecuta pip (se verifica con `instalacion.json` y
  con el tiempo de modificación del venv).
- Sin `--extras`, `faster_whisper` no puede importarse desde el venv.
