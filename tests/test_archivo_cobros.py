import io
import zipfile
from datetime import date

import pytest
from fastapi.testclient import TestClient

from database import obtener_conexion
from main import app

PAGADOR = {"pagador_nombres": "Sofía", "pagador_apellidos": "Núñez", "pagador_identidad": "0801-1999-12345", "metodo": "efectivo"}


@pytest.fixture(scope="module")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def recepcion(cliente, entrar):
    return entrar(cliente, "recepcion")


def vender(cliente, encabezado, fecha=None) -> dict:
    """Vende un repuesto; con `fecha` la venta queda en ese día (como si el tiempo hubiera pasado)."""
    r = cliente.post("/ventas", json={"repuesto_id": 1, "cantidad": 1, **PAGADOR}, headers=encabezado)
    assert r.status_code == 201, r.text
    if fecha:
        with obtener_conexion() as con:
            con.execute("UPDATE ventas SET fecha = ? WHERE id = ?", (f"{fecha} 10:00:00", r.json()["id"]))
    return r.json()


def archivo(cliente, encabezado) -> dict:
    return {p["periodo"]: p for p in cliente.get("/cobros/archivo", headers=encabezado).json()}


def test_los_meses_y_los_anios_terminados_se_archivan_solos(cliente, recepcion):
    venta = vender(cliente, recepcion, "2021-11-30")
    vender(cliente, recepcion, "2021-12-31")
    vender(cliente, recepcion)
    guardado = archivo(cliente, recepcion)
    assert guardado["2021-11"]["cobros"] == guardado["2021-12"]["cobros"] == 1
    assert (guardado["2021"]["cobros"], guardado["2021"]["efectivo"]) == (2, venta["total"] * 2)
    # El mes y el año en curso todavía no se archivan
    hoy = date.today().isoformat()
    assert hoy[:7] not in guardado and hoy[:4] not in guardado
    # Pedirlo otra vez no lo vuelve a guardar
    assert archivo(cliente, recepcion)["2021"] == guardado["2021"]


def test_pdf_y_excel_de_cada_periodo(cliente, recepcion, entrar):
    venta = vender(cliente, recepcion, "2022-05-10")
    for periodo, titulo in (("2022-05", "Mayo 2022"), ("2022", "Por mes"), (date.today().isoformat()[:7], "Archivo de cobros")):
        pdf = cliente.get(f"/cobros/archivo/{periodo}/pdf", headers=recepcion)
        assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF") and titulo.encode("cp1252") in pdf.content
        excel = cliente.get(f"/cobros/archivo/{periodo}/xlsx", headers=entrar(cliente, "admin"))
        assert cliente.get(f"/cobros/archivo/{periodo}/xlsx", headers=recepcion).status_code == 403
        assert f"cobros-{periodo}.xlsx" in excel.headers["content-disposition"]
        hoja = zipfile.ZipFile(io.BytesIO(excel.content)).read("xl/worksheets/sheet1.xml").decode()
        assert (venta["numero_factura"] in hoja) == periodo.startswith("2022")
    assert cliente.get("/cobros/archivo/1999/pdf", headers=recepcion).status_code == 404
    assert cliente.get("/cobros/archivo/2022-13/pdf", headers=recepcion).status_code == 400
    for ruta in ("/cobros/archivo", "/cobros/archivo/2022/pdf"):
        assert cliente.get(ruta, headers=entrar(cliente, "mecanico")).status_code == 403


def test_si_cambia_un_cobro_archivado_el_periodo_se_rehace(cliente, recepcion):
    venta = vender(cliente, recepcion, "2020-03-01")
    otra = vender(cliente, recepcion, "2020-03-02")
    assert archivo(cliente, recepcion)["2020-03"]["cobros"] == 2
    with obtener_conexion() as con:
        con.execute("DELETE FROM movimientos WHERE venta_id IN (?, ?)", (venta["id"], otra["id"]))
        con.execute("DELETE FROM ventas WHERE id = ?", (venta["id"],))
    assert archivo(cliente, recepcion)["2020"]["cobros"] == 1
    with obtener_conexion() as con:
        con.execute("DELETE FROM ventas WHERE id = ?", (otra["id"],))
    assert not {"2020", "2020-03"} & archivo(cliente, recepcion).keys()


def test_la_factura_es_aparte_del_comprobante_viejo(cliente, recepcion):
    venta = vender(cliente, recepcion)
    with obtener_conexion() as con:
        con.execute("UPDATE ventas SET pdf = ?, factura = NULL WHERE id = ?", (b"comprobante viejo", venta["id"]))
    factura = cliente.get(f"/ventas/{venta['id']}/pdf", headers=recepcion).content
    assert b"Factura" in factura and b"Valor en letras" in factura and b"CAI" in factura
    with obtener_conexion() as con:
        fila = con.execute("SELECT pdf, factura FROM ventas WHERE id = ?", (venta["id"],)).fetchone()
    assert tuple(fila) == (b"comprobante viejo", factura)


def test_cada_proyecto_trae_la_fecha_y_hora_de_su_ultimo_pago(cliente, recepcion):
    for cobro in cliente.get("/cobros", headers=recepcion).json():
        fechas = [p["fecha"] for p in cliente.get(f"/ordenes/{cobro['id']}/cobro", headers=recepcion).json()["pagos"]]
        assert cobro["ultimo_pago"] == max(fechas, default=None)


def test_el_historial_trae_al_cliente_para_buscarlo(cliente, recepcion):
    historial = cliente.get("/cobros/historial", headers=recepcion).json()
    assert all(c["cliente"] for c in historial if c["tipo"] != "venta")
