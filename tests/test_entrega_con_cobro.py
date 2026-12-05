from itertools import count

import pytest
from fastapi.testclient import TestClient

from main import app

numeros = count(1)
PAGADOR = {
    "pagador_nombres": "Luis",
    "pagador_apellidos": "Mejía",
    "pagador_identidad": "0801-1985-00077",
    "metodo": "efectivo",
}


@pytest.fixture(scope="module")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def recepcion(cliente, entrar):
    return entrar(cliente, "recepcion")


def crear(cliente, encabezado, ruta, datos):
    r = cliente.post(ruta, json=datos, headers=encabezado)
    assert r.status_code == 201, r.text
    return r.json()


def proyecto_listo(cliente, recepcion, anticipo=0):
    """Proyecto de L 800 que ya quedó listo; opcionalmente con un anticipo."""
    n = next(numeros)
    dueno = crear(cliente, recepcion, "/clientes", {"nombre": "Cliente que retira", "telefono": "9999-5555"})
    vehiculo = crear(cliente, recepcion, "/vehiculos", {
        "placa": f"ENT-{n:04d}", "marca": "Kia", "modelo": "Rio", "anio": 2021, "cliente_id": dueno["id"]})
    mecanico = crear(cliente, recepcion, "/mecanicos", {"nombre": f"Mecánico de entregas {n}"})
    orden = crear(cliente, recepcion, "/ordenes", {
        "vehiculo_id": vehiculo["id"], "mecanico_id": mecanico["id"], "mano_obra": 800})
    if anticipo:
        crear(cliente, recepcion, f"/ordenes/{orden['id']}/pagos", {"monto": anticipo, "tipo": "anticipo", **PAGADOR})
    for _ in range(2):
        assert cliente.post(f"/ordenes/{orden['id']}/avanzar", headers=recepcion).status_code == 200
    return orden["id"]


def test_sin_pagos_se_cobra_todo_al_entregar(cliente, recepcion):
    orden = proyecto_listo(cliente, recepcion)
    # Con saldo no se entrega sin cobrar, ni por el camino viejo
    assert cliente.post(f"/ordenes/{orden}/avanzar", headers=recepcion).status_code == 400
    assert cliente.post(f"/ordenes/{orden}/entregar", headers=recepcion).status_code == 400
    # Ni con un cobro a medias
    r = cliente.post(f"/ordenes/{orden}/entregar", json={"pago": {"monto": 300, **PAGADOR}}, headers=recepcion)
    assert r.status_code == 400 and "800" in r.json()["detail"]

    r = cliente.post(f"/ordenes/{orden}/entregar", json={"pago": {"monto": 800, **PAGADOR}}, headers=recepcion)
    assert r.status_code == 200, r.text
    cobro = r.json()
    assert (cobro["estado"], cobro["saldo"], len(cobro["pagos"])) == ("entregado", 0, 1)
    assert cobro["pagos"][0]["tipo"] == "pago"


def test_con_abono_solo_se_cobra_lo_que_falta(cliente, recepcion):
    orden = proyecto_listo(cliente, recepcion, anticipo=500)
    r = cliente.post(f"/ordenes/{orden}/entregar", json={"pago": {"monto": 300, **PAGADOR}}, headers=recepcion)
    assert r.status_code == 200, r.text
    cobro = r.json()
    assert (cobro["estado"], cobro["saldo"]) == ("entregado", 0)
    assert [p["monto"] for p in cobro["pagos"]] == [500, 300]


def test_ya_pagado_solo_se_entrega(cliente, recepcion):
    orden = proyecto_listo(cliente, recepcion, anticipo=800)
    r = cliente.post(f"/ordenes/{orden}/entregar", json={"pago": {"monto": 1, **PAGADOR}}, headers=recepcion)
    assert r.status_code == 400
    r = cliente.post(f"/ordenes/{orden}/entregar", headers=recepcion)
    assert r.status_code == 200, r.text
    assert (r.json()["estado"], len(r.json()["pagos"])) == ("entregado", 1)
    # Ya entregado no se vuelve a entregar
    assert cliente.post(f"/ordenes/{orden}/entregar", headers=recepcion).status_code == 400
