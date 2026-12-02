import pytest
from fastapi.testclient import TestClient

from asistente import normalizar
from main import app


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


@pytest.fixture(scope="module")
def mecanico(cliente, entrar):
    return entrar(cliente, "mecanico")


@pytest.fixture(scope="module")
def auxiliar(cliente, entrar):
    return entrar(cliente, "auxiliar")


def preguntar(cliente, encabezado, pregunta):
    r = cliente.post("/asistente", json={"pregunta": pregunta}, headers=encabezado)
    assert r.status_code == 200, r.text
    return r.json()


def vistas(respuesta):
    return [a["vista"] for a in respuesta["acciones"]]


def test_normaliza_tildes_y_signos():
    assert normalizar("¿Cuántos están LISTOS?") == "cuantos estan listos"


def test_pide_sesion(cliente):
    assert cliente.post("/asistente", json={"pregunta": "hola"}).status_code == 401


def test_saluda_y_sugiere(cliente, recepcion):
    r = preguntar(cliente, recepcion, "Hola")
    assert r["texto"].startswith("¡Hola") and r["sugerencias"]


def test_datos_del_taller_para_recepcion(cliente, recepcion):
    listos = preguntar(cliente, recepcion, "¿Qué carros están listos?")
    assert "ordenes" in vistas(listos) and ("listo" in listos["texto"] or "No hay" in listos["texto"])
    assert "cobros" in vistas(preguntar(cliente, recepcion, "¿Quién nos debe?"))
    caja = preguntar(cliente, recepcion, "¿Cómo va la caja hoy?")
    assert "caja de hoy" in caja["texto"] and vistas(caja) == ["caja"]
    assert vistas(preguntar(cliente, recepcion, "¿Qué repuestos se están acabando?"))[0] == "repuestos"
    assert vistas(preguntar(cliente, recepcion, "pedidos de proveedores"))[0] == "proveedores"
    assert vistas(preguntar(cliente, recepcion, "mecánicos libres"))[0] == "mecanicos"


def test_guias_paso_a_paso(cliente, recepcion, admin):
    guia = preguntar(cliente, recepcion, "¿Cómo registro un proyecto?")
    assert guia["texto"] == "Registrar un proyecto:" and guia["lineas"][0].startswith("1.")
    assert preguntar(cliente, recepcion, "¿cómo cierro la caja?")["texto"] == "Cerrar la caja:"
    # Solo la administración ve la guía de cuentas
    assert preguntar(cliente, admin, "¿Cómo creo una cuenta de usuario?")["texto"] == "Crear una cuenta:"
    assert preguntar(cliente, recepcion, "¿Cómo creo una cuenta de usuario?")["texto"] != "Crear una cuenta:"


def test_busca_por_placa(cliente, recepcion):
    r = preguntar(cliente, recepcion, "qué pasa con el hcd-3456")
    assert r["texto"].startswith("HCD-3456 es un") and any(l.startswith("Último proyecto") for l in r["lineas"])
    assert "No encontré" in preguntar(cliente, recepcion, "ZZZ-0000")["texto"]


def test_el_mecanico_solo_ve_lo_suyo(cliente, mecanico):
    trabajos = preguntar(cliente, mecanico, "¿Qué trabajos tengo?")
    assert vistas(trabajos) == ["trabajos"]
    creditos = preguntar(cliente, mecanico, "¿Cuántos créditos tengo?")
    assert "créditos" in creditos["texto"] and vistas(creditos) == ["perfil"]
    assert preguntar(cliente, mecanico, "¿Cómo pido material?")["texto"] == "Pedir material:"
    # No recibe los datos de dinero del taller
    deuda = preguntar(cliente, mecanico, "¿Quién nos debe?")
    assert "cobros" not in vistas(deuda)


def test_el_auxiliar_ve_sus_tareas(cliente, auxiliar):
    assert "bandeja" in vistas(preguntar(cliente, auxiliar, "¿Qué tareas tengo?"))
    assert vistas(preguntar(cliente, auxiliar, "¿Qué pedidos vienen en camino?")) == ["pedidos"]
    assert preguntar(cliente, auxiliar, "¿Cómo acepto una tarea?")["texto"] == "Aceptar una tarea:"


def test_no_entiende(cliente, recepcion):
    r = preguntar(cliente, recepcion, "xyzzy plugh")
    assert r["texto"].startswith("No entendí") and r["sugerencias"]


def test_pregunta_demasiado_larga(cliente, recepcion):
    assert cliente.post("/asistente", json={"pregunta": "a" * 301}, headers=recepcion).status_code in (400, 422)
