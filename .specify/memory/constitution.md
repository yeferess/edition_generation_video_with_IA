<!--
Informe de impacto de sincronización
- Cambio de versión: plantilla sin versión → 1.0.0 (adopción inicial)
- Principios: se reemplazan los 5 marcadores de la plantilla por los 13 principios de
  docs/constitucion-borrador.md (I–XIII), sin agregar ni quitar ninguno.
- Aclaraciones incorporadas (confirmadas por el usuario el 2026-12-02):
  - III: si una capacidad opcional no tiene proveedor base (p. ej. transcripción), el flujo
    sigue sin esa capacidad (sin subtítulos) y avisa al usuario.
  - III vs XIII: manda XIII; las interfaces de proveedor se crean cuando una feature las usa.
  - VII: identificadores en español sin tildes ni ñ.
  - VIII: si la empresa no configura `descarga_temporal`, el valor predeterminado es `true`.
- Secciones agregadas: "Restricciones de entrega y plataforma", "Flujo de desarrollo",
  "Gobernanza" (todas en lugar de los marcadores de la plantilla).
- Secciones eliminadas: ninguna.
- Pendientes:
  - docs/plan-consolidado.md §4 define en `proveedores/base.py` las interfaces
    GeneradorImagen y GeneradorVideo sin feature que las use: contradice XIII; ajustar al planear.
  - docs/plan-consolidado.md §8 debe reflejar el comportamiento sin
    transcriptor disponible (principio III).
  - Las plantillas de .specify/templates leen esta constitución en tiempo de ejecución; no se
    modificaron.
-->
# Constitución de editor-videos

## Principios fundamentales

### I. Separar "qué hacer" de "cómo hacerlo"

- Claude decide la edición y la expresa SIEMPRE como un plan JSON.
- Un renderizador en Python ejecuta el plan.
- Ningún skill ni comando DEBE construir comandos de FFmpeg por su cuenta: toda ejecución pasa
  por la CLI `python -m editorvideo`.

**Justificación**: mantener la decisión creativa separada de la ejecución hace que el
resultado sea reproducible, validable y comprobable sin depender del modelo.

### II. Todo plan se valida antes de ejecutarse

- Ningún plan DEBE llegar a previsualizar ni a renderizar sin pasar `editorvideo validar`.
- La validación combina el esquema (Pydantic) con la comprobación contra archivos reales:
  existencia de los archivos, tiempos dentro de la duración, ids del catálogo y perfiles
  existentes.
- Un plan inválido produce un error en español que nombra el campo, nunca un video defectuoso.

**Justificación**: un error claro antes de renderizar cuesta segundos; un video defectuoso
cuesta minutos de render y la confianza del cliente.

### III. FFmpeg siempre funciona

- FFmpeg es el renderizador predeterminado y el respaldo de cualquier otro renderizador.
- Todo proveedor opcional (Hyperframes, transcripción por API, IA futura) DEBE poder fallar
  sin romper el flujo: se cae al proveedor base y se avisa al usuario.
- Si una capacidad opcional no tiene proveedor base disponible (p. ej. no hay ningún
  transcriptor instalado ni configurado), el flujo continúa sin esa capacidad (p. ej. sin
  subtítulos) y se avisa al usuario en español.
- Este principio define cómo se comporta un proveedor cuando existe; no obliga a crear
  interfaces de proveedores que ninguna feature actual usa (ver XIII).

**Justificación**: el cliente siempre debe recibir un video; las mejoras opcionales nunca
pueden ser un punto único de falla.

### IV. Multiplataforma real

- El motor DEBE funcionar en Windows y macOS, y en Linux para el entorno de Cowork.
- Las rutas se manejan con `pathlib`, sin asumir separadores.
- Las rutas se prueban con espacios y acentos (p. ej. `Mis Videos/Entrevista Ñandú.mp4`).
- El motor no usa comandos de shell específicos de un sistema operativo.

**Justificación**: el cliente final trabaja en Windows o macOS con nombres de carpeta reales,
que suelen tener espacios y acentos.

### V. Compatible con Cowork y Claude Code

- No existe un directorio `bin/` en la raíz del plugin.
- Las rutas del plugin se escriben con `${CLAUDE_PLUGIN_ROOT}` en el cuerpo de skills y
  comandos.
- El estado persistente (venv, modelos, cachés globales) vive solo en `${CLAUDE_PLUGIN_DATA}`.
- Los datos del cliente viven solo en su carpeta de trabajo, nunca dentro del plugin.
- El plugin pesa menos de 200 MB y tiene menos de 5.000 archivos; no se empaquetan binarios
  ni modelos.
- `claude plugin validate` DEBE pasar sin errores en cada entrega.

**Justificación**: son los requisitos para que el mismo plugin se instale y actualice en
ambos entornos sin perder estado ni mezclar datos del cliente.

### VI. Secretos fuera del código

- Ninguna llave de API aparece en el código, en la configuración versionada ni en los logs.
- Las llaves se leen de variables de entorno.
- Los mensajes de error nunca imprimen el valor de un secreto.

**Justificación**: el plugin se distribuye y sus logs se comparten al pedir soporte; un
secreto filtrado ahí es imposible de retirar.

### VII. Español

- Los nombres de módulos, funciones y variables de dominio están en español, escritos sin
  tildes ni ñ (p. ej. `duracion`, `transcripcion`, `anio`).
- Los mensajes al usuario, la CLI, los skills, los comandos y la documentación están en
  español con ortografía completa.

**Justificación**: el cliente y el equipo trabajan en español; evitar tildes y ñ en los
identificadores elimina problemas de codificación e importación entre sistemas.

### VIII. Referencias de terceros: máxima información, nada guardado

- De una URL de referencia se obtiene toda la información posible siguiendo la cascada
  definida en el plan.
- La descarga temporal es configurable por la empresa (`descarga_temporal`). Si la empresa no
  la configura, el valor predeterminado es `true`; la empresa puede desactivarla.
- Si hay descarga temporal, el video, el audio y los fotogramas se borran SIEMPRE (bloque
  `finally` más verificación de carpeta vacía). Solo se conservan texto y números.
- Nunca se usan cookies, contraseñas ni sesiones del navegador.

**Justificación**: las referencias solo guían al agente; el contenido de terceros no debe
quedar almacenado y la empresa asume la decisión sobre las condiciones de uso de cada
plataforma.

### IX. Los ejemplos malos son reglas, no modelos

- Un ejemplo malo solo se usa para derivar reglas explícitas que el revisor comprueba.
- Nunca se entrega un ejemplo malo al planificador como referencia a imitar.

**Justificación**: mostrarle al planificador lo que no se quiere tiende a reproducirlo; una
regla explícita se puede comprobar.

### X. Memoria versionada y mínima

- Solo existen `estilo-cliente.md` (vigente) y `estilo-cliente.anterior.md`.
- La lógica de versión y estado vive en código determinista (`memoria.py`).
- Ningún cambio a la memoria se escribe sin mostrar el antes y el después y recibir la
  confirmación del usuario.
- El planificador nunca lee la versión anterior, salvo al revertir.

**Justificación**: la memoria del cliente condiciona cada edición; debe ser pequeña,
auditable y reversible en un paso.

### XI. El usuario decide en los puntos de no retorno

- El render final requiere que el cliente haya elegido explícitamente en el chat un plan y
  una plataforma o formato.
- Un video final existente no se sobrescribe sin confirmación.

**Justificación**: el render final y la sobrescritura son costosos o irreversibles; esas
decisiones son del cliente.

### XII. Probado antes de entregado

- Motor Python: cada criterio de aceptación tiene una prueba pytest; el flujo completo se
  prueba con material generado por FFmpeg, sin material real.
- Skills y comandos: sus propiedades se miden con evals del plugin.
- Ninguna tarea se marca completa con pruebas fallando.

**Justificación**: un criterio sin prueba es una promesa sin verificar; el material sintético
hace las pruebas reproducibles y libres de datos del cliente.

### XIII. Simplicidad

- Dependencias mínimas: lo que FFmpeg resuelve no se resuelve con otra librería.
- Las dependencias pesadas (faster-whisper, librosa) son extras opcionales.
- No se crean abstracciones que no use al menos una feature actual. Esto incluye las
  interfaces de proveedores: se crean cuando una feature las necesita.

**Justificación**: cada dependencia y cada abstracción tiene costo de instalación,
mantenimiento y prueba; solo se paga cuando aporta valor hoy.

## Restricciones de entrega y plataforma

- Salida de video: la definen los perfiles del plan; todo render pasa por la CLI del motor
  (I) y por la validación (II).
- Proveedores opcionales: el render en la nube de terceros que envíe material del cliente a
  un tercero permanece desactivado.
- Entorno: Python ≥ 3.10 y FFmpeg disponibles en el sistema del cliente; el motor verifica el
  entorno y explica en español cómo instalar lo que falte.

## Flujo de desarrollo

- El proyecto se desarrolla con SDD (Spec Kit): especificación → plan → tareas →
  implementación.
- No se implementa nada que no esté en `tasks.md` de la feature en curso.
- Las pruebas se escriben antes de cada implementación (XII).
- Cada plan (`/speckit-plan`) incluye una verificación explícita contra estos 13 principios;
  toda desviación se justifica por escrito o se corrige.

## Gobernanza

- Esta constitución manda sobre cualquier spec, plan, tarea o guía del proyecto. Si un
  artefacto la contradice, se corrige el artefacto, no la constitución.
- Enmiendas: se proponen por escrito con su motivo, las aprueba el responsable del proyecto
  y se aplican con `/speckit-constitution`, incluyendo un plan de migración para los
  artefactos afectados.
- Versionado semántico:
  - MAYOR: eliminación o redefinición incompatible de un principio o regla de gobernanza.
  - MENOR: principio o sección nuevos, o guía ampliada de forma material.
  - PARCHE: aclaraciones, redacción y correcciones sin cambio de significado.
- Cumplimiento: cada revisión de código y cada `/speckit-analyze` verifica el cumplimiento;
  la complejidad adicional se justifica de forma explícita. La guía de trabajo diaria está
  en `CLAUDE.md`.

**Versión**: 1.0.0 | **Ratificada**: 2026-12-02 | **Última enmienda**: 2026-12-02
