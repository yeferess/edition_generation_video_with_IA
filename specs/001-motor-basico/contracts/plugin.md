# Contrato: esqueleto del plugin (HU9)

**`plugins/editor-videos/.claude-plugin/plugin.json`**:

- Campos: `name: "editor-videos"`, `description` en español, `version: "0.1.0"`.
- No declara skills ni comandos: llegan en la feature 2.

**Reglas**:

- No hay `bin/` en ningún nivel del plugin.
- No hay `CLAUDE.md` dentro del plugin.
- Ni binarios ni modelos. La única excepción es la fuente libre de `config/fuentes/`, que es
  un archivo de datos (research R6).
- Menos de 200 MB y menos de 5.000 archivos.

**`README.md` del plugin**, en español:

1. Requisitos.
2. Verificar el entorno.
3. Instalar.
4. Ejemplo completo con el material de prueba: generar, analizar con `simulado`, validar,
   seleccionar, previsualizar y renderizar.

| Comprobación | Resultado esperado |
|---|---|
| `claude plugin validate plugins/editor-videos` | Sin errores |
| `claude --plugin-dir ./plugins/editor-videos` | El plugin aparece como `editor-videos` |
| Búsqueda de directorios `bin` | Ninguno |
