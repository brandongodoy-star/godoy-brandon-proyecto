import io
import zipfile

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


@pytest.fixture(scope="module")
def admin(cliente, entrar):
    return entrar(cliente, "admin")


@pytest.fixture(scope="module")
def auxiliar(cliente, entrar):
    return entrar(cliente, "auxiliar")


def crear(cliente, encabezado, ruta, datos):
    r = cliente.post(ruta, json=datos, headers=encabezado)
    assert r.status_code == 201, r.text
    return r.json()


# ---------- Factura del proyecto ----------
def test_factura_con_todo_lo_que_se_hizo(cliente, recepcion):
    r = cliente.get("/ordenes/1/factura", headers=recepcion)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert "factura-FAC-000001.pdf" in r.headers["content-disposition"]
    for texto in ("FAC-000001", "Cambio de aceite y filtros", "Filtro de aceite", "Mano de obra", "Equipo que lo reparó", "Pagos"):
        assert texto.encode("cp1252") in r.content
    assert cliente.get("/ordenes/99999/factura", headers=recepcion).status_code == 404


# ---------- Tipo de auto ----------
def test_tipo_de_auto(cliente, recepcion):
    dueno = crear(cliente, recepcion, "/clientes", {"nombre": "Dueña del eléctrico", "telefono": "9999-7777"})
    auto = crear(cliente, recepcion, "/vehiculos", {"placa": "ELE-0001", "marca": "BYD", "modelo": "Dolphin", "anio": 2024,
                                                     "cliente_id": dueno["id"], "transmision": "electrica"})
    assert auto["transmision"] == "electrica"
    sin_tipo = crear(cliente, recepcion, "/vehiculos", {"placa": "MEC-9999", "marca": "Kia", "modelo": "Picanto", "anio": 2015, "cliente_id": dueno["id"]})
    assert sin_tipo["transmision"] == "mecanica"
    malo = {"placa": "XXX-0001", "marca": "Kia", "modelo": "Rio", "anio": 2015, "cliente_id": dueno["id"], "transmision": "a pedal"}
    assert cliente.post("/vehiculos", json=malo, headers=recepcion).status_code == 400


def test_solo_la_administracion_elimina_mecanicos(cliente, recepcion, admin):
    mecanico = crear(cliente, recepcion, "/mecanicos", {"nombre": "Mecánico de paso"})
    assert cliente.delete(f"/mecanicos/{mecanico['id']}", headers=recepcion).status_code == 403
    assert cliente.delete(f"/mecanicos/{mecanico['id']}", headers=admin).status_code == 200


# ---------- Cierre de caja ----------
def test_cierre_de_caja_de_un_dia(cliente, recepcion, admin):
    # El 5 de octubre de los datos de prueba hubo un anticipo de L 1,000 en efectivo
    resumen = cliente.get("/caja/resumen?fecha=2026-10-05", headers=recepcion).json()
    assert (resumen["cerrada"], resumen["cobros"], resumen["efectivo"], resumen["total"]) == (False, 1, 1000, 1000)

    cierre = crear(cliente, recepcion, "/caja/cierres", {"fecha": "2026-10-05", "efectivo_contado": 950, "notas": "Faltan 50"})
    assert (cierre["diferencia"], cierre["cerrado_por"], cierre["total"]) == (-50, "recepcion", 1000)
    assert cliente.get("/caja/resumen?fecha=2026-10-05", headers=recepcion).json()["cerrada"] is True
    assert cliente.post("/caja/cierres", json={"fecha": "2026-10-05", "efectivo_contado": 1000}, headers=recepcion).status_code == 409
    assert cliente.post("/caja/cierres", json={"fecha": "2099-01-01", "efectivo_contado": 0}, headers=recepcion).status_code == 400

    pdf = cliente.get(f"/caja/cierres/{cierre['id']}/pdf", headers=recepcion).content
    for texto in ("Cierre de caja", "2026-10-05", "Faltan 50", "Falta"):
        assert texto.encode("cp1252") in pdf
    assert any(c["id"] == cierre["id"] for c in cliente.get("/caja/cierres", headers=recepcion).json())
    # Solo la administración reabre
    assert cliente.delete(f"/caja/cierres/{cierre['id']}", headers=recepcion).status_code == 403
    assert cliente.delete(f"/caja/cierres/{cierre['id']}", headers=admin).status_code == 200


def test_con_la_caja_de_hoy_cerrada_no_se_cobra(cliente, recepcion, admin):
    cierre = crear(cliente, recepcion, "/caja/cierres", {"efectivo_contado": 0})
    try:
        venta = {"repuesto_id": 1, "cantidad": 1, "metodo": "efectivo", "pagador_nombres": "Ana", "pagador_apellidos": "Paz",
                 "pagador_identidad": "0801-1990-55555"}
        r = cliente.post("/ventas", json=venta, headers=recepcion)
        assert r.status_code == 400 and "ya se cerró" in r.json()["detail"]
    finally:
        cliente.delete(f"/caja/cierres/{cierre['id']}", headers=admin)
    assert cliente.post("/ventas", json=venta, headers=recepcion).status_code == 201


# ---------- Excel y PDF en administración ----------
def test_excel_y_pdf_de_la_administracion(cliente, recepcion, admin):
    for ruta, hoja in (("/reportes/excel", "Reportes"), ("/comprobantes/excel", "Cobros")):
        r = cliente.get(ruta, headers=admin)
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
        libro = zipfile.ZipFile(io.BytesIO(r.content))
        assert f'name="{hoja}"'.encode() in libro.read("xl/workbook.xml")
        assert b"<row" in libro.read("xl/worksheets/sheet1.xml")
        assert cliente.get(ruta, headers=recepcion).status_code == 403
    listado = cliente.get("/reportes/listado.pdf", headers=admin)
    assert listado.status_code == 200 and b"Listado de reportes" in listado.content


# ---------- Ayudantes ----------
def test_el_ayudante_avisa_a_la_administracion(cliente, auxiliar, admin):
    aviso = crear(cliente, auxiliar, "/auxiliar/avisos", {"tipo": "reporte", "titulo": "Cajas mojadas", "descripcion": "Entró agua a la bodega 2."})
    assert (aviso["autor"], aviso["estado"]) == ("Auxiliar de Operaciones", "abierto")
    assert any(a["id"] == aviso["id"] for a in cliente.get("/auxiliar/avisos", headers=auxiliar).json())
    visto = cliente.post(f"/avisos-auxiliares/{aviso['id']}/visto", headers=admin).json()
    assert visto["estado"] == "visto"
    assert cliente.get("/avisos-auxiliares", headers=auxiliar).status_code == 403


def test_mensajeria_con_los_ayudantes(cliente, recepcion, auxiliar):
    yo = cliente.get("/auth/yo", headers=auxiliar).json()
    enviados = crear(cliente, recepcion, "/mensajes-auxiliares", {"usuario_ids": [yo["id"]], "asunto": "Ordenar cajas", "texto": "Hoy toca la bodega 1."})
    mensaje = enviados[0]
    assert (mensaje["direccion"], mensaje["auxiliar"]) == ("a_auxiliar", "Auxiliar de Operaciones")
    assert cliente.post(f"/auxiliar/mensajes/{mensaje['id']}/leido", headers=auxiliar).status_code == 200

    respuesta = crear(cliente, auxiliar, "/auxiliar/mensajes", {"asunto": "Re: Ordenar cajas", "texto": "Listo, ya quedó."})
    assert respuesta["direccion"] == "a_recepcion"
    assert cliente.post(f"/mensajes-auxiliares/{respuesta['id']}/leido", headers=recepcion).status_code == 200
    # El ayudante no marca como leído lo que él mismo envió
    assert cliente.post(f"/auxiliar/mensajes/{respuesta['id']}/leido", headers=auxiliar).status_code == 404
    assert cliente.post("/mensajes-auxiliares", json={"usuario_ids": [1], "asunto": "Hola", "texto": "Para el admin"}, headers=recepcion).status_code == 404


def test_ayudante_ocupado_y_pedidos_que_llegan(cliente, recepcion, admin, auxiliar):
    tarea = crear(cliente, recepcion, "/tareas", {"tipo": "otro", "titulo": "Ordenar la bodega 3"})
    cliente.post(f"/auxiliar/tareas/{tarea['id']}/aceptar", headers=auxiliar)
    yo = cliente.get("/auth/yo", headers=auxiliar).json()
    ayudante = next(a for a in cliente.get("/tareas/auxiliares", headers=recepcion).json() if a["id"] == yo["id"])
    assert (ayudante["tarea_en_curso"], ayudante["titulo_en_curso"]) == (tarea["id"], "Ordenar la bodega 3")

    # El ayudante ve lo que viene en camino y confirma que llegó (un pedido propio de esta prueba)
    pedido = crear(cliente, recepcion, "/pedidos", {"proveedor_id": 2, "productos": [{"repuesto_id": 4, "codigo": "BUJ-1", "cantidad": 4}]})
    cliente.post(f"/pedidos/{pedido['id']}/en-camino", json={"camion_placa": "C 111222", "conductor": "Luis Sosa"}, headers=recepcion)
    assert any(p["id"] == pedido["id"] for p in cliente.get("/auxiliar/pedidos", headers=auxiliar).json())
    recibido = cliente.post(f"/auxiliar/pedidos/{pedido['id']}/recibido", headers=auxiliar).json()
    assert (recibido["estado"], recibido["recibido_por"]) == ("recibido", "auxiliar")
