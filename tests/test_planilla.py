"""Pagos al personal (planilla) y proveedores solo para la administración."""

import os
import sqlite3
from datetime import date

import pytest
from fastapi.testclient import TestClient

import planilla
from main import app

MES = date.today().strftime("%Y-%m")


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


def empleado(datos, nombre):
    return next(e for e in datos["empleados"] if e["nombre"] == nombre)


def test_recepcion_no_maneja_proveedores_ni_pedidos(cliente, recepcion, admin):
    for ruta in ("/proveedores", "/pedidos", "/pedidos/1", "/pedidos/1/pdf"):
        assert cliente.get(ruta, headers=recepcion).status_code == 403, ruta
        assert cliente.get(ruta, headers=admin).status_code == 200, ruta
    assert cliente.post("/proveedores", json={"nombre": "No debe"}, headers=recepcion).status_code == 403
    pedido = {"proveedor_id": 1, "productos": [{"repuesto_id": 1, "cantidad": 1}]}
    assert cliente.post("/pedidos", json=pedido, headers=recepcion).status_code == 403
    respuesta = cliente.post("/asistente", json={"pregunta": "pedidos de proveedores"}, headers=recepcion).json()
    assert "administración" in respuesta["texto"]


def test_solo_la_administracion_ve_la_planilla(cliente, recepcion):
    assert cliente.get(f"/planilla?periodo={MES}", headers=recepcion).status_code == 403
    assert cliente.post("/planilla/pagos", json={}, headers=recepcion).status_code == 403


def test_planilla_calcula_sueldo_comision_y_descuentos(cliente, admin):
    datos = cliente.get(f"/planilla?periodo={MES}", headers=admin).json()
    nombres = {e["nombre"] for e in datos["empleados"]}
    assert {"Marvin Cruz", "Luis Mejía"} <= nombres
    assert "Hugo Banegas" not in nombres  # inactivo y sin pago ese mes

    ayudante = empleado(datos, "Luis Mejía")
    assert ayudante["sueldo_base"] == planilla.SUELDO_AYUDANTE and ayudante["puesto"].startswith("Ayudante")
    maestro = empleado(datos, "Marvin Cruz")
    assert maestro["sueldo_base"] == planilla.SUELDO_MECANICO["Maestro"]
    assert maestro["ihss"] == round(maestro["sueldo_base"] * planilla.IHSS, 2)
    assert maestro["rap"] == round(maestro["sueldo_base"] * planilla.RAP, 2)
    assert maestro["total"] == round(maestro["sueldo_base"] + maestro["comision"] - maestro["ihss"] - maestro["rap"], 2)
    recepcionista = next(e for e in datos["empleados"] if e["puesto"].startswith("Recepción"))
    assert recepcionista["sueldo_base"] == planilla.SUELDO_BASE["recepcion"] and "cobrados" in recepcionista["detalle_comision"]
    assert datos["tasas"]["comision_lider"] == planilla.COMISION_LIDER


def test_la_comision_del_mecanico_sale_de_la_mano_de_obra_entregada(cliente, admin):
    mes = "2026-01"
    con = sqlite3.connect(os.environ["TALLER_BD"])
    orden, lider = con.execute("SELECT id, mecanico_id FROM ordenes_servicio WHERE estado = 'entregado' AND mano_obra > 0 LIMIT 1").fetchone()
    con.execute("UPDATE ordenes_servicio SET fecha_entrega = '2026-01-15' WHERE id = ?", (orden,))
    con.commit()
    total = con.execute("SELECT SUM(mano_obra) FROM ordenes_servicio WHERE mecanico_id = ? AND estado = 'entregado' AND fecha_entrega LIKE ?",
                        (lider, mes + "%")).fetchone()[0]
    nombre = con.execute("SELECT nombre FROM mecanicos WHERE id = ?", (lider,)).fetchone()[0]
    con.close()
    fila = empleado(cliente.get(f"/planilla?periodo={mes}", headers=admin).json(), nombre)
    assert fila["comision"] >= round(total * planilla.COMISION_LIDER, 2) and "como líder" in fila["detalle_comision"]


def test_pagar_genera_boleta_en_pdf_y_no_se_paga_dos_veces(cliente, admin):
    datos = cliente.get(f"/planilla?periodo={MES}", headers=admin).json()
    e = empleado(datos, "Andrea Castro")
    pago = {"periodo": MES, "tipo": e["tipo"], "empleado_id": e["empleado_id"], "metodo": "transferencia",
            "referencia": "TR-778", "bono": 500}
    r = cliente.post("/planilla/pagos", json=pago, headers=admin)
    assert r.status_code == 201, r.text
    hecho = r.json()
    assert hecho["numero"].startswith("PL-") and hecho["bono"] == 500
    assert hecho["total"] == round(e["total"] + 500, 2) and hecho["pagado_por"] == "admin"

    boleta = cliente.get(f"/planilla/pagos/{hecho['id']}/pdf", headers=admin)
    assert boleta.status_code == 200 and boleta.content.startswith(b"%PDF")
    assert cliente.post("/planilla/pagos", json=pago, headers=admin).status_code == 400

    despues = cliente.get(f"/planilla?periodo={MES}", headers=admin).json()
    assert empleado(despues, "Andrea Castro")["pago"]["id"] == hecho["id"]
    assert despues["pagados"] == datos["pagados"] + 1
    assert any(p["id"] == hecho["id"] for p in cliente.get(f"/planilla/pagos?periodo={MES}", headers=admin).json())

    assert cliente.delete(f"/planilla/pagos/{hecho['id']}", headers=admin).status_code == 200
    assert empleado(cliente.get(f"/planilla?periodo={MES}", headers=admin).json(), "Andrea Castro")["pago"] is None


def test_historial_del_mes_en_excel_y_pdf(cliente, admin):
    usuario = next(e for e in cliente.get(f"/planilla?periodo={MES}", headers=admin).json()["empleados"] if e["tipo"] == "usuario")
    cliente.post("/planilla/pagos", json={"periodo": MES, "tipo": "usuario", "empleado_id": usuario["empleado_id"], "metodo": "efectivo"},
                 headers=admin)
    excel = cliente.get(f"/planilla/excel?periodo={MES}", headers=admin)
    assert excel.status_code == 200 and excel.content.startswith(b"PK")
    assert f"planilla-{MES}.xlsx" in excel.headers["content-disposition"]
    pdf = cliente.get(f"/planilla/pdf?periodo={MES}", headers=admin)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_meses_que_no_se_pueden_pagar(cliente, admin):
    assert cliente.get("/planilla?periodo=2026-13", headers=admin).status_code in (400, 422)
    futuro = f"{date.today().year + 1}-01"
    assert cliente.get(f"/planilla?periodo={futuro}", headers=admin).status_code == 400
    malo = {"periodo": MES, "tipo": "usuario", "empleado_id": 999999, "metodo": "efectivo"}
    assert cliente.post("/planilla/pagos", json=malo, headers=admin).status_code == 404
    assert cliente.post("/planilla/pagos", json={**malo, "metodo": "tarjeta"}, headers=admin).status_code == 400


def test_la_planilla_se_agrupa_por_rango_de_trabajo(cliente, admin):
    empleados = cliente.get(f"/planilla?periodo={MES}", headers=admin).json()["empleados"]
    orden = ["administracion", "recepcion", "auxiliar", "mecanico", "ayudante"]
    rangos = [e["rango"] for e in empleados]
    assert rangos == sorted(rangos, key=orden.index)
    assert set(rangos) == set(orden)
    assert empleado({"empleados": empleados}, "Andrea Castro")["rango"] == "ayudante"
    assert all(e["puesto"].startswith("Mecánico") for e in empleados if e["rango"] == "mecanico")
    # Dentro de cada rango, de mayor a menor sueldo base
    for rango in orden:
        sueldos = [e["sueldo_base"] for e in empleados if e["rango"] == rango]
        assert sueldos == sorted(sueldos, reverse=True)
