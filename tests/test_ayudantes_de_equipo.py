"""Acompañantes avisados de su líder y mecánicos que solo pueden ser ayudantes."""

from itertools import count

import pytest
from fastapi.testclient import TestClient

from main import app

numeros = count(500)


@pytest.fixture(scope="module")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def recepcion(cliente, entrar):
    return entrar(cliente, "recepcion")


@pytest.fixture(scope="module")
def admin(cliente, entrar):
    return entrar(cliente, "admin")


def crear(cliente, encabezado, ruta, datos, esperado=201):
    r = cliente.post(ruta, json=datos, headers=encabezado)
    assert r.status_code == esperado, r.text
    return r.json()


def mecanico(cliente, recepcion, admin, entrar, **extra):
    n = next(numeros)
    ficha = crear(cliente, recepcion, "/mecanicos", {"nombre": f"Mecánico ayudante {n}", **extra})
    usuario = f"ayudante_{n}"
    crear(cliente, admin, "/usuarios", {"username": usuario, "password": "secreto123", "rol": "mecanico", "mecanico_id": ficha["id"]})
    return ficha, entrar(cliente, usuario, "secreto123")


def vehiculo(cliente, recepcion):
    dueno = crear(cliente, recepcion, "/clientes", {"nombre": "Dueño de ayudantes", "telefono": "9999-0001"})
    return crear(
        cliente, recepcion, "/vehiculos",
        {"placa": f"AYU-{next(numeros):04d}", "marca": "Kia", "modelo": "Rio", "anio": 2020, "cliente_id": dueno["id"]},
    )


def mensajes_de_equipo(cliente, encabezado):
    r = cliente.get("/mecanico/mensajes", headers=encabezado)
    assert r.status_code == 200, r.text
    return [m for m in r.json() if m["asunto"].startswith("Le tocó con")]


def test_los_acompanantes_reciben_el_nombre_de_su_lider(cliente, recepcion, admin, entrar):
    lider, de_lider = mecanico(cliente, recepcion, admin, entrar)
    ana, de_ana = mecanico(cliente, recepcion, admin, entrar)
    auto = vehiculo(cliente, recepcion)
    orden = crear(cliente, recepcion, "/ordenes", {"vehiculo_id": auto["id"], "mecanico_id": lider["id"], "equipo": [ana["id"]]})

    avisos = mensajes_de_equipo(cliente, de_ana)
    assert len(avisos) == 1
    aviso = avisos[0]
    assert aviso["orden_id"] == orden["id"] and aviso["direccion"] == "a_mecanico"
    assert lider["nombre"] in aviso["asunto"]
    assert f"Diríjase con {lider['nombre']}" in aviso["texto"] and auto["placa"] in aviso["texto"]
    # El líder no recibe ese aviso
    assert mensajes_de_equipo(cliente, de_lider) == []


def test_al_editar_solo_se_avisa_a_los_nuevos_o_a_todos_si_cambia_el_lider(cliente, recepcion, admin, entrar):
    lider, _ = mecanico(cliente, recepcion, admin, entrar)
    otro_lider, _ = mecanico(cliente, recepcion, admin, entrar)
    ana, de_ana = mecanico(cliente, recepcion, admin, entrar)
    beto, de_beto = mecanico(cliente, recepcion, admin, entrar)
    auto = vehiculo(cliente, recepcion)
    datos = {"vehiculo_id": auto["id"], "mecanico_id": lider["id"], "equipo": [ana["id"]]}
    orden = crear(cliente, recepcion, "/ordenes", datos)

    r = cliente.put(f"/ordenes/{orden['id']}", json={**datos, "equipo": [ana["id"], beto["id"]]}, headers=recepcion)
    assert r.status_code == 200, r.text
    assert len(mensajes_de_equipo(cliente, de_ana)) == 1
    assert len(mensajes_de_equipo(cliente, de_beto)) == 1

    r = cliente.put(
        f"/ordenes/{orden['id']}", json={**datos, "mecanico_id": otro_lider["id"], "equipo": [ana["id"], beto["id"]]},
        headers=recepcion,
    )
    assert r.status_code == 200, r.text
    for encabezado in (de_ana, de_beto):
        avisos = mensajes_de_equipo(cliente, encabezado)
        assert len(avisos) == 2 and otro_lider["nombre"] in avisos[0]["asunto"] + avisos[1]["asunto"]


def test_un_solo_ayudante_va_en_el_equipo_pero_no_dirige(cliente, recepcion, admin, entrar):
    lider, _ = mecanico(cliente, recepcion, admin, entrar)
    ayudante, de_ayudante = mecanico(cliente, recepcion, admin, entrar, solo_ayudante=True)
    assert ayudante["solo_ayudante"] is True
    auto = vehiculo(cliente, recepcion)

    error = crear(cliente, recepcion, "/ordenes", {"vehiculo_id": auto["id"], "mecanico_id": ayudante["id"]}, esperado=400)
    assert "solo ayudante" in error["detail"]

    crear(cliente, recepcion, "/ordenes", {"vehiculo_id": auto["id"], "mecanico_id": lider["id"], "equipo": [ayudante["id"]]})
    assert len(mensajes_de_equipo(cliente, de_ayudante)) == 1
    perfil = cliente.get("/mecanico/perfil", headers=de_ayudante)
    assert perfil.status_code == 200 and perfil.json()["solo_ayudante"] is True


def test_los_ayudantes_vienen_en_los_datos_de_ejemplo(cliente, recepcion):
    ayudantes = [m for m in cliente.get("/mecanicos", headers=recepcion).json() if m["solo_ayudante"]]
    assert {m["nombre"] for m in ayudantes} >= {"Luis Mejía", "Andrea Castro"}
