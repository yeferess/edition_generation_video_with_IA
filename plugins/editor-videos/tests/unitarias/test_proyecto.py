"""Rutas del proyecto del cliente (docs/plan-consolidado.md §5)."""

import pytest

from editorvideo.errores import ErrorEsperable
from editorvideo.proyecto import Proyecto


@pytest.fixture
def proyecto(tmp_path):
    raiz = tmp_path / "Mi Espacio" / "proyectos" / "Proyecto Ñandú"
    raiz.mkdir(parents=True)
    return Proyecto(raiz)


def test_rutas_del_proyecto(proyecto):
    raiz = proyecto.raiz

    assert proyecto.nombre == "Proyecto Ñandú"
    assert proyecto.entrada == raiz / "entrada"
    assert proyecto.originales == raiz / "entrada" / "originales"
    assert proyecto.referencias == raiz / "entrada" / "referencias"
    assert proyecto.ejemplos_buenos == raiz / "entrada" / "ejemplos" / "buenos"
    assert proyecto.ejemplos_malos == raiz / "entrada" / "ejemplos" / "malos"
    assert proyecto.solicitud == raiz / "entrada" / "solicitud.txt"
    assert proyecto.trabajo == raiz / "trabajo"
    assert proyecto.analisis == raiz / "trabajo" / "analisis"
    assert proyecto.planes == raiz / "trabajo" / "planes"
    assert proyecto.temporal == raiz / "trabajo" / "temporal"
    assert proyecto.seleccion == raiz / "trabajo" / "seleccion.json"
    assert proyecto.registro == raiz / "trabajo" / "registro.txt"
    assert proyecto.salida == raiz / "salida"
    assert proyecto.propuestas == raiz / "salida" / "propuestas"
    assert proyecto.final == raiz / "salida" / "final"


def test_espacio_es_dos_niveles_arriba(proyecto, tmp_path):
    assert proyecto.espacio == (tmp_path / "Mi Espacio").resolve()


def test_ruta_relativa_se_vuelve_absoluta(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert Proyecto("Mis Videos/Proyecto Ñandú").raiz == (tmp_path / "Mis Videos" / "Proyecto Ñandú").resolve()


def test_resolver_plan_por_nombre(proyecto):
    proyecto.planes.mkdir(parents=True)
    plan = proyecto.planes / "plan-a.v1.json"
    plan.write_text("{}", encoding="utf-8")

    assert proyecto.resolver_plan("plan-a.v1.json") == plan


def test_resolver_plan_por_ruta(proyecto, tmp_path):
    plan = tmp_path / "otra carpeta" / "plan ñ.json"
    plan.parent.mkdir()
    plan.write_text("{}", encoding="utf-8")

    assert proyecto.resolver_plan(str(plan)) == plan.resolve()


def test_resolver_plan_inexistente(proyecto):
    with pytest.raises(ErrorEsperable) as error:
        proyecto.resolver_plan("plan-z.v1.json")

    assert "no existe el plan «plan-z.v1.json»" in error.value.mensaje
