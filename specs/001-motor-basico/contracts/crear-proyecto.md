# Contrato: `editorvideo crear-proyecto` (HU3)

```text
python -m editorvideo crear-proyecto PROYECTO
```

**Efecto**: crea las carpetas que falten.

```text
PROYECTO/
├── entrada/originales/  entrada/referencias/  entrada/ejemplos/buenos/  entrada/ejemplos/malos/
├── entrada/solicitud.txt        # vacío; solo se crea si no existe
├── trabajo/
└── salida/propuestas/  salida/final/
```

| Situación | Salida | Código |
|---|---|---|
| La ruta no existe | `Proyecto creado en PROYECTO` | 0 |
| El proyecto ya existe | `El proyecto ya existía; se completaron las carpetas que faltaban` | 0 |
| La ruta existe y es un archivo | `Error: PROYECTO es un archivo, no una carpeta` | 1 |

**Garantía**: nunca borra ni sobrescribe archivos existentes (FR-008).

**Pruebas**:

- Se crea en `Mis Videos/Proyecto Ñandú`.
- Si se vuelve a crear con un archivo en `entrada/originales/` y un `solicitud.txt` con
  contenido, ambos quedan intactos (se compara su hash).
