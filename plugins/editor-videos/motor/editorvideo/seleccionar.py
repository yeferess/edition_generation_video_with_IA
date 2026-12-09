"""Guarda la elección de plan y perfil en `trabajo/seleccion.json` (data-model.md §3).

En la feature 2 lo ejecuta el skill después de que el cliente elige en el chat (principio XI).
"""

from datetime import datetime, timezone

from editorvideo.errores import ErrorEsperable
from editorvideo.esquemas.seleccion import Seleccion
from editorvideo.perfiles import MODO_PREDETERMINADO
from editorvideo.proyecto import Proyecto
from editorvideo.validar import ruta_plan_de, validar_plan


def seleccionar(
    proyecto: Proyecto,
    plan_argumento: str,
    perfil: str,
    ancho: int | None = None,
    alto: int | None = None,
    modo: str | None = None,
) -> tuple[Seleccion, list[str]]:
    ruta = proyecto.resolver_plan(plan_argumento)
    plan, avisos = validar_plan(proyecto, ruta, perfil, ancho, alto)

    # La selección guarda id y versión; el render busca el plan por ese nombre.
    esperado = ruta_plan_de(proyecto, plan.id, plan.version)
    if ruta.resolve() != esperado.resolve():
        raise ErrorEsperable(
            f"el plan {plan.id} v{plan.version} debe estar guardado como «{esperado.name}» en trabajo/planes/"
        )

    seleccion = Seleccion(
        version_esquema=1,
        plan_id=plan.id,
        plan_version=plan.version,
        perfil=perfil,
        ancho=ancho,
        alto=alto,
        modo_encuadre=modo or MODO_PREDETERMINADO,
        elegido_en=datetime.now(timezone.utc),
    )
    proyecto.trabajo.mkdir(parents=True, exist_ok=True)
    proyecto.seleccion.write_text(seleccion.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return seleccion, avisos
