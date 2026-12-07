# Contrato: `editorvideo seleccionar` (prerrequisito de HU8)

```text
python -m editorvideo seleccionar PROYECTO PLAN --perfil P [--ancho N --alto N] [--modo-encuadre {recortar,rellenar}]
```

**Efecto**:

- Valida el plan y el perfil con las mismas reglas que `validar`.
- Si todo es válido, escribe `trabajo/seleccion.json` (`data-model.md` §3) con `elegido_en`
  igual a la hora actual.
- `modo_encuadre` es `rellenar` por defecto.

| Situación | Salida | Código |
|---|---|---|
| Correcto | `Selección guardada: plan-a v1, perfil instagram_reel, modo rellenar` | 0 |
| El plan o el perfil no son válidos | Los mismos errores de `validar` | 1 |

**Nota**: en la feature 2 este comando lo ejecuta el skill después de que el cliente elige en
el chat (principio XI). En la feature 1 lo usan el desarrollador y las pruebas.
