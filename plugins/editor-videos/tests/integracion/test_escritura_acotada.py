"""El motor solo escribe dentro del proyecto (RNF-003)."""

import pytest

pytestmark = pytest.mark.requiere_ffmpeg


def test_solo_escribe_dentro_del_proyecto(tmp_path, ejecutar_cli):
    temporal_sistema = tmp_path / "temporal del sistema"
    temporal_sistema.mkdir()
    espacio = tmp_path / "Mi Espacio"
    proyecto = espacio / "proyectos" / "Proyecto Ñandú"
    entorno = {"TMP": str(temporal_sistema), "TEMP": str(temporal_sistema), "TMPDIR": str(temporal_sistema)}

    pasos = [
        ("generar-prueba", proyecto),
        ("analizar", proyecto, "--transcriptor", "simulado"),
        ("validar", proyecto, "plan-a.v1.json"),
        ("previsualizar", proyecto, "plan-a.v1.json"),
        ("seleccionar", proyecto, "plan-a.v1.json", "--perfil", "instagram_reel"),
        ("renderizar", proyecto),
    ]
    for argumentos in pasos:
        resultado = ejecutar_cli(*argumentos, env=entorno, cwd=tmp_path)
        assert resultado.returncode == 0, f"{argumentos[0]}: {resultado.stderr}"

    assert list(temporal_sistema.iterdir()) == []
    fuera = [
        r for r in tmp_path.rglob("*")
        if r.is_file() and proyecto not in r.parents and temporal_sistema not in r.parents
    ]
    assert fuera == []
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted([temporal_sistema.name, espacio.name])
    assert not any((proyecto / "trabajo" / "temporal").iterdir())
