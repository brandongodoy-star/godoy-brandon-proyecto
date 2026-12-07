from datetime import date

import pytest
from fastapi.testclient import TestClient

from gamas import clasificar
from main import app

HOY = date(2026, 12, 6)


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


@pytest.mark.parametrize(
    "marca, modelo, anio, transmision, gama",
    [
        ("Toyota", "Yaris", 2022, "mecanica", "estandar"),
        ("Toyota", "Hilux", 2020, "automatica", "premium"),
        ("Toyota", "Land Cruiser Prado", 2021, "automatica", "lujo"),
        ("Mercedes-Benz", "Clase C", 2021, "automatica", "lujo"),
        ("mercedes benz", "GLA", 2023, "automatica", "lujo"),
        ("Kia", "Sportage", 2021, "semiautomatica", "premium"),
        # Un eléctrico o híbrido de modelo común sube un escalón
        ("Nissan", "Leaf", 2020, "electrica", "premium"),
        ("Toyota", "Corolla", 2021, "hibrida", "premium"),
        # Con más de 15 años baja un escalón, pero uno de marca de lujo no baja de gama media
        ("Toyota", "Hilux", 2005, "mecanica", "estandar"),
        ("BMW", "Serie 3", 2004, "automatica", "premium"),
        ("Honda", "Civic", 2001, "mecanica", "estandar"),
        # El acabado «LX» del Civic no lo vuelve de lujo
        ("Honda", "Civic LX", 2019, "automatica", "estandar"),
    ],
)
def test_gama_segun_los_datos(marca, modelo, anio, transmision, gama):
    assert clasificar(marca, modelo, anio, transmision, hoy=HOY)["categoria"] == gama


def test_explica_por_que():
    motivos = clasificar("Toyota", "Hilux", 2005, "mecanica", hoy=HOY)["motivos"]
    assert motivos == ["Camioneta o modelo de gama media", "Tiene 21 años: baja un escalón"]


def test_la_gama_se_calcula_al_guardar(cliente, recepcion, admin):
    dueno = cliente.post("/clientes", json={"nombre": "Dueña", "telefono": "9999-1111"}, headers=recepcion).json()
    datos = {"placa": "GAM-0001", "marca": "Porsche", "modelo": "Cayenne", "anio": 2022,
             "cliente_id": dueno["id"], "transmision": "automatica", "categoria": "estandar"}
    vehiculo = cliente.post("/vehiculos", json=datos, headers=recepcion).json()
    # Aunque se mande otra categoría, se ignora: la gama la deciden los datos
    assert vehiculo["categoria"] == "lujo"
    cambio = {**datos, "marca": "Suzuki", "modelo": "Swift", "transmision": "semiautomatica"}
    vehiculo = cliente.put(f"/vehiculos/{vehiculo['id']}", json=cambio, headers=admin).json()
    assert (vehiculo["categoria"], vehiculo["transmision"]) == ("estandar", "semiautomatica")


def test_vista_previa_de_la_gama(cliente, recepcion):
    r = cliente.get("/vehiculos/gama", params={"marca": "Tesla", "modelo": "Model 3", "anio": 2023,
                                               "transmision": "electrica"}, headers=recepcion)
    assert r.status_code == 200
    assert r.json()["categoria"] == "lujo"
    assert r.json()["motivos"] == ["Marca de lujo"]


def test_tuerquita_nombra_la_clase_y_la_gama(cliente, admin):
    r = cliente.post("/asistente", json={"pregunta": "qué pasa con el HKL-4821"}, headers=admin)
    assert "(automático, gama de lujo)" in r.json()["texto"]


def test_todas_las_clases_tienen_nombre():
    from typing import get_args

    from gamas import NOMBRE_CLASE
    from modelos import Transmision
    from repositorios import NOMBRE_TRANSMISION

    assert set(get_args(Transmision)) == set(NOMBRE_CLASE) == set(NOMBRE_TRANSMISION)
