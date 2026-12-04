import io
import sqlite3
import zipfile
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


# ---------- Pedidos: pedido → factura del proveedor y en camino → recibido → pago → daño ----------
@pytest.fixture
def pedido(cliente, recepcion):
    # Solo se elige el producto y la cantidad: el código, la tanda y el costo salen de los datos del proveedor
    datos = {
        "proveedor_id": 1,
        "notas": "Urgente para la semana",
        "productos": [
            {"repuesto_id": 6, "cantidad": 10},
            {"producto": "Refrigerante verde 1 galón", "cantidad": 5, "precio_venta": 320},
        ],
    }
    return crear(cliente, recepcion, "/pedidos", datos)


def existencia(cliente, encabezado, repuesto_id):
    return cliente.get(f"/repuestos/{repuesto_id}", headers=encabezado).json()["existencia"]


def factura(pedido, *costos, todos=False):
    """Tanda y costo de los productos nuevos del pedido (o de todos), como los trae la factura del proveedor."""
    productos = [d for d in pedido["productos"] if todos or d["repuesto_id"] is None]
    return [{"detalle_id": d["id"], "tanda": tanda, "costo_unitario": costo}
            for d, (tanda, costo) in zip(productos, costos)]


def hoja(contenido: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(contenido)) as libro:
        return libro.read("xl/worksheets/sheet1.xml").decode("utf-8")


def test_pedido_de_principio_a_fin(cliente, recepcion, admin, pedido):
    assert pedido["codigo"] == f"PED-{pedido['id']:06d}" and pedido["estado"] == "pedido"
    filtro, refrigerante = pedido["productos"]
    assert (filtro["producto"], filtro["codigo"], filtro["tanda"], filtro["costo_unitario"], filtro["total"]) == (
        "Filtro de aire", "FIL-AIR-09", "T-4306", 150, 1500)
    assert (refrigerante["codigo"], refrigerante["tanda"], refrigerante["costo_unitario"]) == (f"NVO-{refrigerante['id']:05d}", None, None)
    assert (pedido["total"], pedido["factura_en"], pedido["pagado"]) == (1500, None, False)
    assert pedido["creado_por_nombre"] == "Recepción"
    ruta = f"/pedidos/{pedido['id']}"

    # Sin factura no se paga
    assert cliente.post(f"{ruta}/pago", headers=recepcion).status_code == 400

    # El proveedor lo despacha con su factura: la tanda y el costo del producto nuevo completan el total a pagar
    camion = {"camion_placa": "c 777888", "camion_descripcion": "Isuzu ELF gris", "conductor": "Pedro Ramos",
              "empresa_transporte": "Fletes Unidos", "factura_proveedor": "FAC-1001", "fecha_estimada": "2026-12-03",
              "productos": factura(pedido, ("R-12", 200))}
    en_camino = cliente.post(f"{ruta}/en-camino", json=camion, headers=recepcion).json()
    assert (en_camino["estado"], en_camino["camion_placa"]) == ("en_camino", "C 777888") and en_camino["fecha_envio"]
    assert en_camino["factura_en"] and en_camino["total"] == 2500
    # Con el total completo se paga solo, con el dinero de la empresa
    assert (en_camino["pagado"], en_camino["pagado_por"], en_camino["metodo_pago"]) == (True, "recepcion", None) and en_camino["fecha_pago"]
    assert [(d["tanda"], d["costo_unitario"], d["total"]) for d in en_camino["productos"]] == [("T-4306", 150, 1500), ("R-12", 200, 1000)]
    contenido = cliente.get(f"{ruta}/pdf", headers=recepcion).content
    for texto in ("C 777888", "Isuzu ELF gris", "Pedro Ramos", "FIL-AIR-09", "T-4306", "Refrigerante verde 1 gal", "L 2,500.00"):
        assert texto.encode("cp1252") in contenido

    # La factura ya no se cambia: ni la tanda, ni el costo, ni su número
    otra = {"productos": factura(pedido, ("X-1", 1))}
    r = cliente.post(f"{ruta}/factura", json=otra, headers=recepcion)
    assert r.status_code == 400 and "no se pueden cambiar" in r.json()["detail"]
    assert cliente.post(f"{ruta}/en-camino", json={**camion, **otra}, headers=recepcion).status_code == 400
    corregido = cliente.post(f"{ruta}/en-camino", json={**camion, "productos": None, "conductor": "Pedro Ramos Hijo",
                                                        "factura_proveedor": "OTRA-9"}, headers=recepcion).json()
    assert (corregido["conductor"], corregido["factura_proveedor"], corregido["total"]) == ("Pedro Ramos Hijo", "FAC-1001", 2500)

    # Solo la administración lo recibe: entra al almacén y el producto nuevo se crea con su código
    antes = existencia(cliente, admin, 6)
    assert cliente.post(f"{ruta}/recibido", headers=recepcion).status_code == 403
    recibido = cliente.post(f"{ruta}/recibido", headers=admin).json()
    assert (recibido["estado"], recibido["recibido_por"]) == ("recibido", "admin")
    assert existencia(cliente, admin, 6) == antes + 10
    nuevo = recibido["productos"][1]
    repuesto_nuevo = cliente.get(f"/repuestos/{nuevo['repuesto_id']}", headers=admin).json()
    assert (repuesto_nuevo["nombre"], repuesto_nuevo["precio"], repuesto_nuevo["existencia"], repuesto_nuevo["codigo"],
            repuesto_nuevo["costo"], repuesto_nuevo["tanda"]) == ("Refrigerante verde 1 galón", 320, 5, nuevo["codigo"], 200, "R-12")
    assert cliente.post(f"{ruta}/recibido", headers=admin).status_code == 400

    # Ya está pagado: queda el comprobante con la firma de quien hizo el pedido
    assert cliente.post(f"{ruta}/pago", headers=admin).status_code == 400
    comprobante = cliente.get(f"{ruta}/comprobante-pago", headers=recepcion)
    assert comprobante.headers["content-type"] == "application/pdf"
    for texto in (f"PAG-{pedido['id']:06d}", "L 2,500.00", "FAC-1001", "Dinero de la empresa", "Recepción", "hizo el pedido"):
        assert texto.encode("cp1252") in comprobante.content

    # Llegaron 2 dañados: se descuentan y queda el reporte (con el camión) para el proveedor
    con_dano = crear(cliente, admin, f"{ruta}/danos", {"detalle_id": nuevo["id"], "cantidad": 2, "descripcion": "Dos galones llegaron rotos y vacíos."})
    dano = con_dano["danos"][0]
    assert (dano["numero"], dano["producto"], dano["codigo"], dano["tanda"], dano["cantidad"]) == (
        f"DAN-{dano['id']:06d}", "Refrigerante verde 1 galón", nuevo["codigo"], "R-12", 2)
    assert existencia(cliente, admin, nuevo["repuesto_id"]) == 3
    reporte = cliente.get(f"/danos/{dano['id']}/pdf", headers=admin).content
    for texto in (nuevo["codigo"], "R-12", "C 777888", "Pedro Ramos", "rotos"):
        assert texto.encode("cp1252") in reporte
    r = cliente.post(f"{ruta}/danos", json={"detalle_id": nuevo["id"], "cantidad": 4, "descripcion": "Más dañados"}, headers=admin)
    assert r.status_code == 400 and "quedan 3" in r.json()["detail"]

    # El reporte del mes en Excel: producto por producto y los totales
    xml = hoja(cliente.get(f"/compras/{pedido['fecha'][:7]}/xlsx", headers=recepcion).content)
    for texto in (pedido["codigo"], "Filtro de aire", "T-4306", "FAC-1001", "Total del mes", "Pagado", "Por pagar"):
        assert texto in xml


def test_correo_para_el_proveedor(cliente, recepcion, admin, pedido):
    ruta = f"/pedidos/{pedido['id']}"
    correo = cliente.get(f"{ruta}/correo?motivo=pedido", headers=recepcion).json()
    assert (correo["para"], correo["copia"]) == ("ventas@repuestos-del-norte.example", "taller@pruebas.example")
    assert pedido["codigo"] in correo["asunto"] and "FIL-AIR-09" in correo["cuerpo"]
    assert correo["enlace"].startswith("mailto:ventas%40repuestos-del-norte.example?cc=taller%40pruebas.example")
    assert pedido["productos"][1]["codigo"] in unquote(correo["enlace"])
    # «Recibido» solo cuando ya llegó
    assert cliente.get(f"{ruta}/correo?motivo=recibido", headers=recepcion).status_code == 400


def test_reglas_del_pedido(cliente, recepcion, admin, pedido):
    ruta = f"/pedidos/{pedido['id']}"
    # Antes de recibirlo no se reportan daños
    r = cliente.post(f"{ruta}/danos", json={"detalle_id": pedido["productos"][0]["id"], "cantidad": 1, "descripcion": "Roto"}, headers=admin)
    assert r.status_code == 400
    # La factura trae cada producto del pedido, una sola vez
    # La factura trae solo los productos nuevos: los del almacén ya tienen su tanda y su costo
    con_del_almacen = {"productos": factura(pedido, ("L-1", 10), ("L-2", 10), todos=True)}
    assert cliente.post(f"{ruta}/factura", json=con_del_almacen, headers=recepcion).status_code == 400
    repetido = {"productos": factura(pedido, ("L-2", 10)) * 2}
    assert cliente.post(f"{ruta}/factura", json=repetido, headers=recepcion).status_code == 400
    sin_costo = {"productos": [{**p, "costo_unitario": 0} for p in factura(pedido, ("L-2", 10))]}
    assert cliente.post(f"{ruta}/factura", json=sin_costo, headers=recepcion).status_code in (400, 422)
    con_factura = cliente.post(f"{ruta}/factura", json={"factura_proveedor": "F-9", "productos": factura(pedido, ("L-2", 20.5))},
                               headers=recepcion).json()
    assert (con_factura["estado"], con_factura["total"], con_factura["factura_proveedor"], con_factura["pagado"]) == ("pedido", 1602.5, "F-9", True)
    # Ya pagado no se cancela; uno sin pagar y sin despachar, sí
    r = cliente.delete(ruta, headers=recepcion)
    assert r.status_code == 400 and "pagado" in r.json()["detail"]
    sin_pagar = crear(cliente, recepcion, "/pedidos", {"proveedor_id": 1, "productos": [{"producto": "Algo nuevo", "cantidad": 1, "precio_venta": 50}]})
    assert not sin_pagar["pagado"]
    assert cliente.delete(f"/pedidos/{sin_pagar['id']}", headers=recepcion).status_code == 200
    assert cliente.get(f"/pedidos/{sin_pagar['id']}", headers=recepcion).status_code == 404

    nuevo_sin_precio = {"proveedor_id": 1, "productos": [{"producto": "Algo nuevo", "cantidad": 1}]}
    assert cliente.post("/pedidos", json=nuevo_sin_precio, headers=recepcion).status_code == 400
    assert cliente.post("/pedidos", json={"proveedor_id": 1, "productos": []}, headers=recepcion).status_code == 400
    assert cliente.get("/compras/2026-13/xlsx", headers=recepcion).status_code in (400, 422)
    assert cliente.get("/pedidos/999999/comprobante-pago", headers=recepcion).status_code == 404


def test_pedido_del_almacen_sale_completo(cliente, recepcion, admin):
    # Todo del almacén: el pedido sale con código, tanda, costo y total, listo para pagar
    pedido = crear(cliente, recepcion, "/pedidos", {"proveedor_id": 1, "productos": [
        {"repuesto_id": 1, "cantidad": 4}, {"repuesto_id": 2, "cantidad": 10}]})
    assert [(d["codigo"], d["tanda"], d["costo_unitario"], d["total"]) for d in pedido["productos"]] == [
        ("FIL-ACE-001", "L-2026-10A", 75, 300), ("ACE-1L-20W", "L-2026-09C", 110, 1100)]
    assert pedido["factura_en"] and pedido["total"] == 1400
    contenido = cliente.get(f"/pedidos/{pedido['id']}/pdf", headers=recepcion).content
    for texto in ("FIL-ACE-001", "L-2026-10A", "L 1,400.00"):
        assert texto.encode("cp1252") in contenido
    assert pedido["pagado"] and cliente.post(f"/pedidos/{pedido['id']}/pago", headers=recepcion).status_code == 400
    # Un producto del almacén sin datos del proveedor espera la factura
    sin_datos = crear(cliente, admin, "/repuestos", {"nombre": "Grasa de chasis", "precio": 90, "existencia": 3})
    pedido = crear(cliente, recepcion, "/pedidos", {"proveedor_id": 1, "productos": [{"repuesto_id": sin_datos["id"], "cantidad": 2}]})
    assert pedido["factura_en"] is None and pedido["productos"][0]["tanda"] is None and not pedido["pagado"]


def test_pedido_se_paga_al_encargarlo(cliente, recepcion):
    # Se paga directo con el dinero de la empresa al hacerlo, y queda su comprobante
    pedido = crear(cliente, recepcion, "/pedidos", {"proveedor_id": 1, "productos": [{"repuesto_id": 1, "cantidad": 2}]})
    assert (pedido["pagado"], pedido["pagado_por"], pedido["total"]) == (True, "recepcion", 150)
    comprobante = cliente.get(f"/pedidos/{pedido['id']}/comprobante-pago", headers=recepcion)
    assert comprobante.status_code == 200 and "Dinero de la empresa".encode("cp1252") in comprobante.content
    assert "Dinero de la empresa".encode("cp1252") in cliente.get(f"/pedidos/{pedido['id']}/pdf", headers=recepcion).content
    # Con productos nuevos, el pago espera la factura del proveedor y entonces se paga solo
    nuevo = crear(cliente, recepcion, "/pedidos", {"proveedor_id": 1, "productos": [
        {"repuesto_id": 1, "cantidad": 1}, {"producto": "Refrigerante", "cantidad": 2, "precio_venta": 300}]})
    assert not nuevo["pagado"]
    pagado = cliente.post(f"/pedidos/{nuevo['id']}/factura", json={"productos": factura(nuevo, ("R-1", 100))}, headers=recepcion).json()
    assert pagado["pagado"] and pagado["total"] == 275


def test_cada_producto_del_almacen_tiene_su_codigo(cliente, admin):
    repuestos = cliente.get("/repuestos", headers=admin).json()
    codigos = [r["codigo"] for r in repuestos]
    assert all(codigos) and len(set(codigos)) == len(codigos)
    nuevo = crear(cliente, admin, "/repuestos", {"nombre": "Líquido de frenos", "precio": 180, "existencia": 4})
    assert nuevo["codigo"] == f"REP-{nuevo['id']:04d}"


def test_historial_de_pedidos(cliente, recepcion, entrar):
    pedidos = cliente.get("/pedidos", headers=recepcion).json()
    assert pedidos == sorted(pedidos, key=lambda p: (p["fecha"], p["id"]), reverse=True)
    assert any(p["estado"] == "en_camino" and p["camion_placa"] == "C 654321" for p in pedidos)
    assert cliente.get("/pedidos?estado=recibido", headers=recepcion).json()[0]["estado"] == "recibido"
    assert cliente.get("/pedidos", headers=entrar(cliente, "mecanico")).status_code == 403
