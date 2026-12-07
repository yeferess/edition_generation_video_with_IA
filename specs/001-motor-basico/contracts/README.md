# Contratos de la CLI: Motor básico de edición

## Convenciones comunes a todos los subcomandos

- **Invocación**: `python -m editorvideo <subcomando> ...`.
  - Los scripts se ejecutan con
    `python ${CLAUDE_PLUGIN_ROOT}/scripts/<script>.py ...`.
- **Ayuda**: `--help` en español para la CLI y para cada subcomando (RNF-001).
- **Códigos de salida**:
  - `0`: correcto. Puede ir acompañado de avisos.
  - `1`: error esperable.
  - `2`: uso incorrecto, según argparse.
- **Salidas**:
  - **stdout**: resultado y avisos, en español. Los avisos empiezan con `Aviso: `.
  - **stderr**: errores, en español, con el formato `Error: <mensaje>`. Nunca aparece
    `Traceback` (RNF-002).
- **Rutas**: se aceptan absolutas o relativas, con espacios y acentos, y se resuelven con
  `pathlib`.
- **Escritura**: solo dentro de `PROYECTO` o de la carpeta de datos del plugin (RNF-003).
- **Plan**: `PLAN` es un nombre de archivo de `PROYECTO/trabajo/planes/` (p. ej.
  `plan-a.v1.json`) o una ruta a un archivo.
- **Perfil** (`validar`, `seleccionar` y `previsualizar`):
  - `--perfil {instagram_reel,instagram_carrusel,tiktok,personalizado}`;
  - `--ancho N` y `--alto N`, solo con `personalizado`;
  - `--modo-encuadre {recortar,rellenar}`.
  - Se validan con las reglas de `data-model.md` §3.

## Índice

| Contrato | Historia |
|---|---|
| [verificar_entorno.md](verificar_entorno.md) | HU1 |
| [instalar.md](instalar.md) | HU2 |
| [crear-proyecto.md](crear-proyecto.md) | HU3 |
| [generar-prueba.md](generar-prueba.md) | HU4 |
| [analizar.md](analizar.md) | HU5 |
| [validar.md](validar.md) | HU6 |
| [seleccionar.md](seleccionar.md) | HU8, prerrequisito |
| [previsualizar.md](previsualizar.md) | HU7 |
| [renderizar.md](renderizar.md) | HU8 |
| [plugin.md](plugin.md) | HU9 |
