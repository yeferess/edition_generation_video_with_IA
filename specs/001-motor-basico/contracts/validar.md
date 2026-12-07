# Contrato: `editorvideo validar` (HU6)

```text
python -m editorvideo validar PROYECTO PLAN [--perfil P [--ancho N --alto N] [--modo-encuadre M]]
python -m editorvideo validar PROYECTO --seleccion
```

**Efecto**: ninguno. Solo lee y nunca modifica el plan (FR-019).

- Con `--perfil`, valida además los argumentos de perfil.
- Con `--seleccion`, valida `trabajo/seleccion.json` y el plan al que apunta.

| Situación | Salida | Código |
|---|---|---|
| Plan válido | `Plan válido: plan-a.v1.json (3 clips, 10,0 s)` | 0 |
| Plan válido, con un clip de orientación distinta al perfil | Lo mismo, más `Aviso: el clip «escena.mp4» es horizontal y el perfil vertical; se ajustará rellenando el espacio con fondo desenfocado` | 0 |
| Falta el archivo de un clip | `Error: clips[1].archivo: no existe el clip «x.mp4» en entrada/originales/` | 1 |
| `hasta <= desde` | `Error: clips[0].hasta (clip «escena.mp4»): debe ser mayor que desde (3,0 s)` | 1 |
| `hasta` supera la duración | `Error: clips[0].hasta (clip «escena.mp4»): 9,0 s supera la duración del clip (7,0 s)` | 1 |
| El perfil no existe | `Error: perfil: «youtube» no existe; perfiles disponibles: …` | 1 |
| Tamaño personalizado impar o ≤ 0 | `Error: ancho: 1081 debe ser par y mayor que 0` | 1 |
| JSON mal formado o campo desconocido | `Error: plan-a.v1.json línea 4: …` o `Error: campo desconocido «musica»` | 1 |

**Regla**: se informan todos los errores encontrados, uno por línea, no solo el primero.

**Pruebas**:

- Un plan mutado por cada regla produce el mensaje esperado, que nombra el campo y el clip.
- El hash del archivo del plan no cambia después de validar.
