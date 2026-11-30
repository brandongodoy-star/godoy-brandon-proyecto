import sqlite3
from datetime import date, timedelta
from itertools import count
from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient

import database
from main import app
from repositorios import meses_completos

numeros = count(1)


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


def crear(cliente, encabezado, ruta, datos):
    r = cliente.post(ruta, json=datos, headers=encabezado)
    assert r.status_code == 201, r.text
    return r.json()


# ---------- Retraso de las deudas ----------
@pytest.mark.parametrize(
    "desde, hasta, meses",
    [("2026-10-07", "2026-11-06", 0), ("2026-10-07", "2026-11-07", 1), ("2026-09-30", "2026-11-30", 2), ("2025-12-15", "2026-01-15", 1)],
)
def test_meses_completos(desde, hasta, meses):
    assert meses_completos(date.fromisoformat(desde), date.fromisoformat(hasta)) == meses


def proyecto_listo(cliente, recepcion, mano_obra=1000):
    n = next(numeros)
    dueno = crear(cliente, recepcion, "/clientes", {"nombre": "Cliente que debe", "telefono": "9999-6666"})
    vehiculo = crear(cliente, recepcion, "/vehiculos", {"placa": f"DEB-{n:04d}", "marca": "Kia", "modelo": "Rio", "anio": 2018, "cliente_id": dueno["id"]})
    mecanico = crear(cliente, recepcion, "/mecanicos", {"nombre": f"Mecánico de deudas {n}"})
    orden = crear(cliente, recepcion, "/ordenes", {"vehiculo_id": vehiculo["id"], "mecanico_id": mecanico["id"], "mano_obra": mano_obra})
    for _ in range(2):
        cliente.post(f"/ordenes/{orden['id']}/avanzar", headers=recepcion)
    return orden


def mover_fecha_listo(orden_id, dias_atras):
    con = sqlite3.connect(database.RUTA_BD)
    con.execute("UPDATE ordenes_servicio SET fecha_listo = ? WHERE id = ?", ((date.today() - timedelta(days=dias_atras)).isoformat(), orden_id))
    con.commit()
    con.close()


def test_la_deuda_corre_desde_que_el_trabajo_quedo_listo(cliente, recepcion):
    orden = proyecto_listo(cliente, recepcion)
    cobro = cliente.get(f"/ordenes/{orden['id']}/cobro", headers=recepcion).json()
    # El disparador anotó la fecha al pasar a «listo»
    assert (cobro["fecha_listo"], cobro["deuda_desde"], cobro["dias_retraso"], cobro["meses_retraso"]) == (date.today().isoformat(),) * 2 + (0, 0)

    mover_fecha_listo(orden["id"], 70)
    cobro = cliente.get(f"/ordenes/{orden['id']}/cobro", headers=recepcion).json()
    assert cobro["dias_retraso"] == 70 and cobro["meses_retraso"] in (2, 3)


def test_lo_pagado_y_lo_activo_no_tienen_retraso(cliente, recepcion):
    pagador = {"pagador_nombres": "Ana", "pagador_apellidos": "Paz", "pagador_identidad": "0801-1990-44444", "metodo": "efectivo"}
    orden = proyecto_listo(cliente, recepcion, mano_obra=300)
    mover_fecha_listo(orden["id"], 45)
    crear(cliente, recepcion, f"/ordenes/{orden['id']}/pagos", {"monto": 300, **pagador})
    pagado = cliente.get(f"/ordenes/{orden['id']}/cobro", headers=recepcion).json()
    assert (pagado["saldo"], pagado["meses_retraso"], pagado["deuda_desde"]) == (0, 0, None)
    activos = [c for c in cliente.get("/cobros", headers=recepcion).json() if c["estado"] in ("recibido", "en reparacion")]
    assert all(c["meses_retraso"] == 0 and c["deuda_desde"] is None for c in activos)


def test_historial_de_cobros_con_fechas(cliente, recepcion, entrar):
    historial = cliente.get("/cobros/historial", headers=recepcion).json()
    assert {c["tipo"] for c in historial} >= {"pago", "anticipo"}
    assert all(len(c["fecha"]) >= 10 for c in historial)  # año-mes-día, para agruparlos por mes
    assert historial == sorted(historial, key=lambda c: (c["fecha"], c["id"]), reverse=True)
    assert cliente.get("/cobros/historial", headers=entrar(cliente, "mecanico")).status_code == 403


# ---------- Proveedores ----------
def test_proveedores(cliente, recepcion, admin):
    proveedor = crear(cliente, recepcion, "/proveedores", {"nombre": "Lubricantes Centro", "correo": "ventas@lubricantes.example"})
    assert (proveedor["pedidos"], proveedor["activo"]) == (0, True)
    assert cliente.post("/proveedores", json={"nombre": "Malo", "correo": "no-es-correo"}, headers=recepcion).status_code == 400
    assert cliente.delete(f"/proveedores/{proveedor['id']}", headers=recepcion).status_code == 403
    assert cliente.delete(f"/proveedores/{proveedor['id']}", headers=admin).status_code == 200
    # Con pedidos en el historial no se elimina
    assert cliente.delete("/proveedores/1", headers=admin).status_code == 400


# ---------- Pedidos: pedido → en camino → recibido → daño ----------
@pytest.fixture
def pedido(cliente, recepcion):
    datos = {
        "proveedor_id": 1,
        "notas": "Urgente para la semana",
        "productos": [
            {"repuesto_id": 6, "codigo": "FIL-AIR-09", "tanda": "L-77", "cantidad": 10, "costo_unitario": 150},
            {"producto": "Refrigerante verde 1 galón", "codigo": "REF-VER-1G", "tanda": "R-12", "cantidad": 5, "costo_unitario": 200, "precio_venta": 320},
        ],
    }
    return crear(cliente, recepcion, "/pedidos", datos)


def existencia(cliente, encabezado, repuesto_id):
    return cliente.get(f"/repuestos/{repuesto_id}", headers=encabezado).json()["existencia"]


def test_pedido_de_principio_a_fin(cliente, recepcion, admin, pedido):
    assert pedido["codigo"] == f"PED-{pedido['id']:06d}" and pedido["estado"] == "pedido"
    assert pedido["productos"][0]["producto"] == "Filtro de aire" and pedido["total"] == 2500
    ruta = f"/pedidos/{pedido['id']}"

    # El proveedor lo despacha: se anota el camión, y aparece en el comprobante
    camion = {"camion_placa": "c 777888", "camion_descripcion": "Isuzu ELF gris", "conductor": "Pedro Ramos",
              "empresa_transporte": "Fletes Unidos", "factura_proveedor": "FAC-1001", "fecha_estimada": "2026-12-03"}
    en_camino = cliente.post(f"{ruta}/en-camino", json=camion, headers=recepcion).json()
    assert (en_camino["estado"], en_camino["camion_placa"]) == ("en_camino", "C 777888") and en_camino["fecha_envio"]
    contenido = cliente.get(f"{ruta}/pdf", headers=recepcion).content
    for texto in ("C 777888", "Isuzu ELF gris", "Pedro Ramos", "FIL-AIR-09", "L-77", "Refrigerante verde 1 gal"):
        assert texto.encode("cp1252") in contenido

    # Solo la administración lo recibe: entra al almacén y el producto nuevo se crea
    antes = existencia(cliente, admin, 6)
    assert cliente.post(f"{ruta}/recibido", headers=recepcion).status_code == 403
    recibido = cliente.post(f"{ruta}/recibido", headers=admin).json()
    assert (recibido["estado"], recibido["recibido_por"]) == ("recibido", "admin")
    assert existencia(cliente, admin, 6) == antes + 10
    nuevo = recibido["productos"][1]
    assert nuevo["repuesto_id"] is not None
    repuesto_nuevo = cliente.get(f"/repuestos/{nuevo['repuesto_id']}", headers=admin).json()
    assert (repuesto_nuevo["nombre"], repuesto_nuevo["precio"], repuesto_nuevo["existencia"]) == ("Refrigerante verde 1 galón", 320, 5)
    assert cliente.post(f"{ruta}/recibido", headers=admin).status_code == 400

    # Llegaron 2 dañados: se descuentan y queda el reporte (con el camión) para el proveedor
    con_dano = crear(cliente, admin, f"{ruta}/danos", {"detalle_id": nuevo["id"], "cantidad": 2, "descripcion": "Dos galones llegaron rotos y vacíos."})
    dano = con_dano["danos"][0]
    assert (dano["numero"], dano["producto"], dano["codigo"], dano["tanda"], dano["cantidad"]) == (
        f"DAN-{dano['id']:06d}", "Refrigerante verde 1 galón", "REF-VER-1G", "R-12", 2)
    assert existencia(cliente, admin, nuevo["repuesto_id"]) == 3
    reporte = cliente.get(f"/danos/{dano['id']}/pdf", headers=admin).content
    for texto in ("REF-VER-1G", "R-12", "C 777888", "Pedro Ramos", "rotos"):
        assert texto.encode("cp1252") in reporte
    r = cliente.post(f"{ruta}/danos", json={"detalle_id": nuevo["id"], "cantidad": 4, "descripcion": "Más dañados"}, headers=admin)
    assert r.status_code == 400 and "quedan 3" in r.json()["detail"]


def test_correo_para_el_proveedor(cliente, recepcion, admin, pedido):
    ruta = f"/pedidos/{pedido['id']}"
    correo = cliente.get(f"{ruta}/correo?motivo=pedido", headers=recepcion).json()
    assert (correo["para"], correo["copia"]) == ("ventas@repuestos-del-norte.example", "taller@pruebas.example")
    assert pedido["codigo"] in correo["asunto"] and "FIL-AIR-09" in correo["cuerpo"]
    assert correo["enlace"].startswith("mailto:ventas%40repuestos-del-norte.example?cc=taller%40pruebas.example")
    assert "REF-VER-1G" in unquote(correo["enlace"])
    # «Recibido» solo cuando ya llegó
    assert cliente.get(f"{ruta}/correo?motivo=recibido", headers=recepcion).status_code == 400


def test_reglas_del_pedido(cliente, recepcion, admin, pedido):
    ruta = f"/pedidos/{pedido['id']}"
    # Antes de recibirlo no se reportan daños; un pedido sin despachar se puede cancelar
    r = cliente.post(f"{ruta}/danos", json={"detalle_id": pedido["productos"][0]["id"], "cantidad": 1, "descripcion": "Roto"}, headers=admin)
    assert r.status_code == 400
    assert cliente.delete(ruta, headers=recepcion).status_code == 200
    assert cliente.get(ruta, headers=recepcion).status_code == 404

    nuevo_sin_precio = {"proveedor_id": 1, "productos": [{"producto": "Algo nuevo", "codigo": "X-1", "cantidad": 1}]}
    assert cliente.post("/pedidos", json=nuevo_sin_precio, headers=recepcion).status_code == 400
    assert cliente.post("/pedidos", json={"proveedor_id": 1, "productos": []}, headers=recepcion).status_code == 400


def test_historial_de_pedidos(cliente, recepcion, entrar):
    pedidos = cliente.get("/pedidos", headers=recepcion).json()
    assert pedidos == sorted(pedidos, key=lambda p: (p["fecha"], p["id"]), reverse=True)
    assert any(p["estado"] == "en_camino" and p["camion_placa"] == "C 654321" for p in pedidos)
    assert cliente.get("/pedidos?estado=recibido", headers=recepcion).json()[0]["estado"] == "recibido"
    assert cliente.get("/pedidos", headers=entrar(cliente, "mecanico")).status_code == 403
