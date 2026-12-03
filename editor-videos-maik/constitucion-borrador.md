# Constitución del proyecto `editor-videos` (borrador)

> Insumo para `/speckit.constitution`. Son reglas que NO se negocian en ninguna feature.
> Cualquier spec, plan o tarea que las contradiga debe corregirse, no la constitución.

## I. Separar "qué hacer" de "cómo hacerlo"
Claude decide la edición produciendo un plan JSON. Un renderizador en Python la ejecuta.
Ningún skill ni comando construye comandos de FFmpeg por su cuenta: siempre pasa por la CLI
`python -m editorvideo`.

## II. Todo plan se valida antes de ejecutarse
Ningún plan llega a previsualizar o renderizar sin pasar `editorvideo validar` (Pydantic +
comprobación contra archivos reales: existencia, tiempos dentro de la duración, ids del
catálogo y perfiles existentes). Un plan inválido produce un error en español que nombra el
campo, nunca un video defectuoso.

## III. FFmpeg siempre funciona
FFmpeg es el renderizador predeterminado y el respaldo. Cualquier proveedor opcional
(Hyperframes, transcripción por API, IA futura) debe poder fallar sin romper el flujo: se cae
al proveedor base y se avisa al usuario.

## IV. Multiplataforma real
Debe funcionar en Windows y macOS (y Linux para el entorno de Cowork). Rutas con `pathlib`,
sin asumir separadores, probadas con espacios y acentos. Nada de comandos de shell
específicos de un sistema en el motor.

## V. Compatible con Cowork y Claude Code
- Sin directorio `bin/` en la raíz del plugin.
- Rutas del plugin con `${CLAUDE_PLUGIN_ROOT}` escrito en el cuerpo de skills y comandos.
- Estado persistente (venv, modelos, cachés globales) solo en `${CLAUDE_PLUGIN_DATA}`.
- Datos del cliente solo en su carpeta de trabajo, nunca dentro del plugin.
- Plugin < 200 MB y < 5.000 archivos; no se empaquetan binarios ni modelos.
- `claude plugin validate` debe pasar sin errores en cada entrega.

## VI. Secretos fuera del código
Ninguna llave de API en código, configuración versionada ni logs. Se leen de variables de
entorno. Los mensajes de error nunca imprimen su valor.

## VII. Español
Código (nombres de módulos, funciones y variables de dominio), mensajes al usuario, CLI,
skills, comandos y documentación en español.

## VIII. Referencias de terceros: máxima información, nada guardado
De una URL se obtiene toda la información posible por la cascada definida. Si hay descarga
temporal, el video, el audio y los fotogramas se borran siempre (bloque `finally` + verificación)
y solo se conservan texto y números. Nunca se usan cookies, contraseñas ni sesiones del
navegador. La descarga temporal es configurable por la empresa.

## IX. Los ejemplos malos son reglas, no modelos
Un ejemplo malo solo se usa para derivar reglas explícitas que el revisor comprueba. Nunca se
entrega como referencia a imitar al planificador.

## X. Memoria versionada y mínima
Solo existen `estilo-cliente.md` (vigente) y `estilo-cliente.anterior.md`. La lógica de
versión y estado vive en código determinista (`memoria.py`). Ningún cambio a la memoria
se escribe sin mostrar el antes/después y recibir confirmación del usuario. El planificador
nunca lee la versión anterior salvo al revertir.

## XI. El usuario decide en los puntos de no retorno
El render final requiere que el cliente haya elegido un plan y una plataforma/formato
explícitamente en el chat. No se sobrescribe un video final existente sin confirmación.

## XII. Probado antes de entregado
- Motor Python: cada criterio de aceptación tiene una prueba pytest; el flujo completo se
  prueba con material generado por FFmpeg, sin material real.
- Skills y comandos: sus propiedades se miden con evals del plugin.
- Ninguna tarea se marca completa con pruebas fallando.

## XIII. Simplicidad
Dependencias mínimas: lo que FFmpeg resuelve no se resuelve con otra librería. Dependencias
pesadas (faster-whisper, librosa) son extras opcionales. Sin abstracciones que no use al
menos una feature actual.
