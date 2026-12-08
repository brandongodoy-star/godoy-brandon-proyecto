"""Facturas con los requisitos del SAR y códigos de descuento que se canjean una sola vez."""

import re
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from database import obtener_conexion
from facturacion import desglose_isv, en_letras
from main import app
from modelos import identidad_hondurena, rtn_hondureno

PAGADOR = {"pagador_nombres": "Sofía", "pagador_apellidos": "Núñez", "pagador_identidad": "0801-1999-12345", "metodo": "efectivo"}
NUMERO = re.compile(r"^\d{3}-\d{3}-\d{2}-\d{8}$")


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


def vender(cliente, encabezado, **extra):
    return cliente.post("/ventas", json={"repuesto_id": 1, "cantidad": 2, **PAGADOR, **extra}, headers=encabezado)


def nuevo_codigo(cliente, admin, codigo, tipo="porcentaje", valor=10, **extra):
    r = cliente.post("/descuentos", json={"codigo": codigo, "tipo": tipo, "valor": valor, **extra}, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()


def proyecto_por_cobrar(cliente, encabezado):
    """Un trabajo listo con saldo y sin código aplicado."""
    return next(c for c in cliente.get("/cobros", headers=encabezado).json()
                if c["estado"] in ("listo", "entregado") and c["saldo"] >= 500 and not c["descuento"])


def test_total_en_letras_y_desglose_del_isv():
    assert en_letras(1250.5) == "MIL DOSCIENTOS CINCUENTA LEMPIRAS CON 50/100"
    assert en_letras(1) == "UN LEMPIRA CON 00/100"
    assert en_letras(21_100) == "VEINTIÚN MIL CIEN LEMPIRAS CON 00/100"
    assert en_letras(2_000_115.07) == "DOS MILLONES CIENTO QUINCE LEMPIRAS CON 07/100"
    gravado, isv = desglose_isv(1150)
    assert (gravado, isv) == (1000, 150)


def test_cada_venta_lleva_factura_del_sar_correlativa(cliente, recepcion):
    a, b = vender(cliente, recepcion).json(), vender(cliente, recepcion).json()
    assert NUMERO.match(a["numero_factura"]) and NUMERO.match(b["numero_factura"])
    assert int(b["numero_factura"][-8:]) == int(a["numero_factura"][-8:]) + 1
    facturas = {f["numero"]: f for f in cliente.get("/facturacion/facturas", headers=recepcion).json()}
    f = facturas[a["numero_factura"]]
    assert f["total"] == a["total"] and round(f["gravado_15"] + f["isv_15"], 2) == f["total"]
    assert f["cliente_rtn"] is None and f["total_letras"].endswith("/100")
    pdf = cliente.get(f"/ventas/{a['id']}/pdf", headers=recepcion).content
    for texto in (a["numero_factura"], "CAI", "Consumidor final", "ISV 15 %", "Rango autorizado", "Fecha límite de emisión",
                  "Importe gravado 15 %", "Valor en letras", "beneficio de todos"):
        assert texto.encode("cp1252") in pdf, texto


def test_la_factura_lleva_el_rtn_del_cliente(cliente, recepcion):
    venta = vender(cliente, recepcion, cliente_rtn="0801-1990-123456").json()
    factura = next(f for f in cliente.get("/facturacion/facturas", headers=recepcion).json() if f["venta_id"] == venta["id"])
    assert factura["cliente_rtn"] == "08011990123456"
    assert vender(cliente, recepcion, cliente_rtn="123").status_code == 400


@pytest.mark.parametrize("identidad, guardada", [
    ("0801-1990-12345", "0801-1990-12345"),
    ("0801199012345", "0801-1990-12345"),     # sin guiones también sirve
    ("1804 2001 00077", "1804-2001-00077"),   # Yoro, El Progreso
])
def test_identidad_hondurena_valida(identidad, guardada):
    assert identidad_hondurena(identidad) == guardada


@pytest.mark.parametrize("identidad, motivo", [
    ("0801-1990-1234", "13 números"),          # le falta un número
    ("P1234567", "13 números"),                # pasaporte o letras
    ("1901-1990-12345", "departamento 19"),    # solo hay 18 departamentos
    ("0829-1990-12345", "municipio 29"),       # Francisco Morazán tiene 28 municipios
    ("1105-1990-12345", "municipio 05"),       # Islas de la Bahía tiene 4
    ("0801-1850-12345", "año 1850"),
    (f"0801-{date.today().year + 1}-12345", "año"),
    ("0801-1990-00000", "00000"),
])
def test_identidad_hondurena_invalida(identidad, motivo):
    with pytest.raises(ValueError, match=motivo):
        identidad_hondurena(identidad)


def test_rtn_hondureno():
    assert rtn_hondureno("0801-1990-123456") == "08011990123456"
    assert rtn_hondureno("08019026123457") == "08019026123457"   # RTN de empresa
    assert rtn_hondureno("") is None and rtn_hondureno(None) is None
    for malo, motivo in (("0801-1990-12345", "14 números"), ("2001-1990-123456", "departamento 20"), ("0300-1990-123456", "municipio 00")):
        with pytest.raises(ValueError, match=motivo):
            rtn_hondureno(malo)


def test_el_cobro_rechaza_identidad_o_rtn_que_no_existen(cliente, recepcion):
    r = vender(cliente, recepcion, pagador_identidad="2001-1990-12345")
    assert r.status_code == 400 and "departamento 20" in str(r.json()["detail"])
    r = vender(cliente, recepcion, cliente_rtn="0899-1990-123456")
    assert r.status_code == 400 and "municipio 99" in str(r.json()["detail"])
    venta = vender(cliente, recepcion, pagador_identidad="0501199812345").json()
    assert venta["pagador_identidad"] == "0501-1998-12345"


def test_un_codigo_se_canjea_una_sola_vez(cliente, recepcion, admin):
    nuevo_codigo(cliente, admin, "UNAVEZ20", valor=20)
    revisado = cliente.get("/descuentos/verificar?codigo=unavez20&base=1000", headers=recepcion).json()
    assert (revisado["estado"], revisado["descuento"], revisado["queda"]) == ("disponible", 200, 800)

    venta = vender(cliente, recepcion, codigo_descuento="unavez20").json()
    assert venta["descuento"] == round(venta["precio_unitario"] * 2 * 0.2, 2)
    assert venta["total"] == round(venta["precio_unitario"] * 2 - venta["descuento"], 2)

    # Segunda vez: no se acepta y explica por qué
    r = vender(cliente, recepcion, codigo_descuento="UNAVEZ20")
    assert r.status_code == 400 and "ya fue usado" in r.json()["detail"] and venta["numero_factura"] in r.json()["detail"]
    r = cliente.get("/descuentos/verificar?codigo=UNAVEZ20", headers=recepcion)
    assert r.status_code == 400 and "una sola vez" in r.json()["detail"]
    # El error deshace todo: la venta rechazada no gastó existencia ni número de factura
    usado = next(c for c in cliente.get("/descuentos", headers=admin).json() if c["codigo"] == "UNAVEZ20")
    assert (usado["estado"], usado["factura"], usado["venta_id"]) == ("usado", venta["numero_factura"], venta["id"])


def test_codigos_que_no_sirven(cliente, recepcion, admin):
    assert cliente.get("/descuentos/verificar?codigo=NOEXISTE", headers=recepcion).status_code == 404
    ayer = (date.today() - timedelta(days=1)).isoformat()
    nuevo_codigo(cliente, admin, "YAVENCIO", vence=ayer)
    r = vender(cliente, recepcion, codigo_descuento="YAVENCIO")
    assert r.status_code == 400 and "venció" in r.json()["detail"]
    # Solo la administración crea, ve y borra códigos; recepción los verifica
    assert cliente.post("/descuentos", json={"codigo": "DERECEPCION", "tipo": "monto", "valor": 50}, headers=recepcion).status_code == 403
    assert cliente.get("/descuentos", headers=recepcion).status_code == 403
    assert cliente.post("/descuentos", json={"codigo": "YAVENCIO", "tipo": "monto", "valor": 50}, headers=admin).status_code == 400
    assert cliente.post("/descuentos", json={"codigo": "MUCHO", "tipo": "porcentaje", "valor": 150}, headers=admin).status_code == 400


def test_codigo_en_un_proyecto_baja_el_saldo(cliente, recepcion, admin):
    nuevo_codigo(cliente, admin, "TALLER300", tipo="monto", valor=300)
    nuevo_codigo(cliente, admin, "OTRO100", tipo="monto", valor=100)
    cobro = proyecto_por_cobrar(cliente, recepcion)
    datos = {**PAGADOR, "tipo": "pago", "monto": 100, "codigo_descuento": "TALLER300"}
    despues = cliente.post(f"/ordenes/{cobro['id']}/pagos", json=datos, headers=recepcion).json()
    assert despues["descuento"] == 300 and despues["total"] == cobro["total"] - 300
    assert despues["saldo"] == round(cobro["saldo"] - 300 - 100, 2)
    pago = max(despues["pagos"], key=lambda p: p["id"])
    assert (pago["descuento"], pago["monto"]) == (300, 100)
    pdf = cliente.get(f"/pagos/{pago['id']}/pdf", headers=recepcion).content
    assert b"TALLER300" in pdf and b"Descuentos y rebajas otorgados" in pdf

    # Un proyecto lleva un solo código
    r = cliente.post(f"/ordenes/{cobro['id']}/pagos", json={**datos, "codigo_descuento": "OTRO100"}, headers=recepcion)
    assert r.status_code == 400 and "ya tiene un código" in r.json()["detail"]
    assert next(c for c in cliente.get("/descuentos", headers=admin).json() if c["codigo"] == "OTRO100")["estado"] == "disponible"

    # Si se anula el pago, la factura queda anulada (no se borra) y el código vuelve a servir
    assert cliente.delete(f"/pagos/{pago['id']}", headers=admin).status_code == 200
    anulada = next(f for f in cliente.get("/facturacion/facturas", headers=admin).json() if f["numero"] == pago["numero_factura"])
    assert anulada["anulada"] and anulada["pago_id"] is None
    assert cliente.get("/descuentos/verificar?codigo=TALLER300", headers=recepcion).status_code == 200
    assert cliente.get(f"/ordenes/{cobro['id']}/cobro", headers=recepcion).json()["total"] == cobro["total"]
    # El número anulado no se vuelve a usar
    siguiente = vender(cliente, recepcion).json()["numero_factura"]
    assert siguiente > pago["numero_factura"]


def test_sin_cai_vigente_no_se_factura(cliente, recepcion, admin):
    resumen = cliente.get("/facturacion", headers=admin).json()
    actual = resumen["talonario"]
    assert resumen["emisor"]["rtn"] and not actual["vencido"] and actual["restantes"] > 0
    assert cliente.get("/facturacion", headers=recepcion).status_code == 403
    with obtener_conexion() as con:
        con.execute("UPDATE talonarios_sar SET fecha_limite = '2020-01-31' WHERE id = ?", (actual["id"],))
    try:
        r = vender(cliente, recepcion)
        assert r.status_code == 400 and "venció" in r.json()["detail"]
    finally:
        with obtener_conexion() as con:
            con.execute("UPDATE talonarios_sar SET fecha_limite = ? WHERE id = ?", (actual["fecha_limite"], actual["id"]))


def test_registrar_un_cai_nuevo(cliente, recepcion, admin):
    actual = cliente.get("/facturacion", headers=admin).json()["talonario"]
    usado = actual["siguiente"] - 1
    nuevo = {"cai": "A1B2C3-D4E5F6-0718293A-4B5C6D-7E8F90-12", "rango_inicial": usado + 1, "rango_final": usado + 1000,
             "fecha_autorizacion": date.today().isoformat(), "fecha_limite": (date.today() + timedelta(days=180)).isoformat()}
    assert cliente.post("/facturacion/talonarios", json=nuevo, headers=admin).status_code == 400  # formato del CAI
    nuevo["cai"] = "A1B2C3-D4E5F6-071829-4B5C6D-7E8F90-12"
    pisado = cliente.post("/facturacion/talonarios", json={**nuevo, "rango_inicial": usado}, headers=admin)
    assert pisado.status_code == 400 and "después del último" in pisado.json()["detail"]
    assert cliente.post("/facturacion/talonarios", json=nuevo, headers=recepcion).status_code == 403
    r = cliente.post("/facturacion/talonarios", json=nuevo, headers=admin)
    assert r.status_code == 201, r.text
    venta = vender(cliente, recepcion).json()
    factura = next(f for f in cliente.get("/facturacion/facturas", headers=admin).json() if f["venta_id"] == venta["id"])
    assert factura["cai"] == nuevo["cai"] and factura["numero"].endswith(f"{usado + 1:08d}")
