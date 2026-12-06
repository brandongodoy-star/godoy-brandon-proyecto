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


def test_entiende_palabras_de_la_calle(cliente, recepcion):
    assert "cobros" in vistas(preguntar(cliente, recepcion, "¿Cuánto pisto nos deben?"))
    assert "ordenes" in vistas(preguntar(cliente, recepcion, "¿Cuáles trocas ya se pueden ir?"))
    assert "repuestos" in vistas(preguntar(cliente, recepcion, "¿Qué refacciones faltan?"))


def test_si_duda_pregunta_sin_mostrar_datos(cliente, recepcion):
    r = preguntar(cliente, recepcion, "plata")
    assert r["texto"].endswith("¿Es esto lo que busca?") and not r["lineas"] and not r["acciones"]
    assert "¿Quién nos debe?" in r["sugerencias"] and "¿Cómo va la caja hoy?" in r["sugerencias"]
    # Al confirmar con el botón llegan los datos
    assert "cobros" in vistas(preguntar(cliente, recepcion, "¿Quién nos debe?"))


def test_tolera_errores_de_escritura(cliente, recepcion):
    r = preguntar(cliente, recepcion, "inventrio")
    assert r["sugerencias"] == ["¿Qué repuestos se están acabando?"] and not r["lineas"]
    assert preguntar(cliente, recepcion, "carros listso")["acciones"]


def test_guia_dudosa_tambien_pregunta(cliente, recepcion):
    r = preguntar(cliente, recepcion, "¿Cómo hago para crar un traslado o un pedido?")
    assert r["texto"].endswith("¿Es esto lo que busca?") and all(s.startswith("¿Cómo hago para") for s in r["sugerencias"])


def test_cada_solicitud_confirmada_se_entiende_sin_dudar():
    """Los botones de «¿Es esto lo que busca?» y las sugerencias siempre llevan directo a los datos o a los pasos."""
    from asistente import GUIAS, INTENCIONES, PIDE_PASOS, PREGUNTAS, SUGERENCIAS, ampliar, elegir, pregunta_guia

    for grupo, intenciones in INTENCIONES.items():
        for _, funcion in intenciones:
            assert elegir(intenciones, ampliar(normalizar(PREGUNTAS[funcion.__name__]))) == (True, [funcion]), funcion.__name__
        guias = [(g[0], g[1]) for g in GUIAS[grupo]]
        for _, titulo in guias:
            assert elegir(guias, ampliar(normalizar(pregunta_guia(titulo)))) == (True, [titulo]), titulo
        for sugerencia in SUGERENCIAS[grupo]:
            texto = ampliar(normalizar(sugerencia))
            segura, _ = elegir(guias, texto) if PIDE_PASOS.search(texto) else elegir(intenciones, texto)
            assert segura, sugerencia


@pytest.mark.parametrize("pregunta, vista", [
    ("¿Cuánto se cobró este mes?", "historial"),
    ("¿Quién es el mejor mecánico?", "puntuaciones"),
    ("¿Qué cliente debe más?", "cobros"),
    ("¿Qué repuestos se usan más?", "repuestos"),
    ("¿Quiénes son los mejores clientes?", "clientes"),
    ("¿Cuánto tarda una reparación?", "ordenes"),
    ("¿Cómo van las calificaciones?", "puntuaciones"),
    ("¿Qué marcas atendemos más?", "vehiculos"),
])
def test_preguntas_avanzadas(cliente, admin, pregunta, vista):
    r = preguntar(cliente, admin, pregunta)
    assert vista in vistas(r) and r["texto"] and not r["texto"].endswith("¿Es esto lo que busca?")


def test_avanzadas_con_datos(cliente, admin):
    assert "L " in preguntar(cliente, admin, "¿Cuánto ganamos este mes?")["texto"]
    deuda = preguntar(cliente, admin, "¿Quién es el mayor deudor?")
    assert deuda["texto"].startswith("El cliente que más debe es") and deuda["lineas"]
    assert preguntar(cliente, admin, "¿Qué pieza se vende más?")["texto"].startswith("El repuesto que más sale es")


def test_avanzada_del_mecanico(cliente, mecanico):
    r = preguntar(cliente, mecanico, "¿Cuántos trabajos he terminado este mes?")
    assert r["texto"].startswith("Este mes ha terminado") and "perfil" in vistas(r)
    # Las avanzadas de la empresa no son para el mecánico
    assert "L " not in preguntar(cliente, mecanico, "¿Qué cliente debe más?")["texto"]
