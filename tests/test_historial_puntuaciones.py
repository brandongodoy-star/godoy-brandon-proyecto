import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="module")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def recepcion(cliente, entrar):
    return entrar(cliente, "recepcion")


def puntuaciones(cliente, encabezado):
    r = cliente.get("/mecanicos/puntuaciones", headers=encabezado)
    assert r.status_code == 200, r.text
    return r.json()


def test_lo_mas_nuevo_va_primero_y_trae_su_proyecto(cliente, recepcion):
    historial = puntuaciones(cliente, recepcion)
    assert historial and [p["fecha"] for p in historial] == sorted((p["fecha"] for p in historial), reverse=True)
    calificada = next(p for p in historial if p["tipo"] == "calificacion" and p["orden_id"])
    assert calificada["placa"] and calificada["vehiculo"] and calificada["mecanico"]
    assert any(p["tipo"] == "inicial" for p in historial)


def test_un_ajuste_queda_en_el_historial(cliente, recepcion):
    antes = len(puntuaciones(cliente, recepcion))
    r = cliente.post("/mecanicos/1/creditos", json={"puntos": 7, "motivo": "Ayudó fuera de horario"}, headers=recepcion)
    assert r.status_code == 200, r.text
    historial = puntuaciones(cliente, recepcion)
    assert len(historial) == antes + 1
    assert (historial[0]["tipo"], historial[0]["puntos"], historial[0]["mecanico_id"]) == ("ajuste", 7, 1)
    assert "Ayudó fuera de horario" in historial[0]["motivo"]


def test_calificar_al_lider_queda_en_el_historial(cliente, recepcion):
    orden = next(o for o in cliente.get("/ordenes", headers=recepcion).json() if o["estado"] == "listo")
    r = cliente.post(f"/ordenes/{orden['id']}/calificar", json={"calificacion": "excelente"}, headers=recepcion)
    assert r.status_code == 200, r.text
    del_lider = next(p for p in puntuaciones(cliente, recepcion)
                     if p["orden_id"] == orden["id"] and p["mecanico_id"] == orden["mecanico_id"])
    assert del_lider["tipo"] == "calificacion" and del_lider["puntos"] > 0


def test_solo_el_personal_lo_ve(cliente, entrar):
    assert cliente.get("/mecanicos/puntuaciones", headers=entrar(cliente, "mecanico")).status_code == 403
    assert cliente.get("/mecanicos/puntuaciones", headers=entrar(cliente, "auxiliar")).status_code == 403
