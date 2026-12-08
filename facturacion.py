"""Facturación según el SAR (Servicio de Administración de Rentas de Honduras) y códigos de descuento.

Cada pago, anticipo o venta lleva una factura con:
- el número correlativo del talonario autorizado: establecimiento-punto de emisión-tipo-correlativo
  (000-001-01-00000001), sin saltos ni repetidos;
- el CAI (Código de Autorización de Impresión), el rango autorizado y la fecha límite de emisión;
- el RTN y los datos del taller, y el nombre y el RTN del cliente (o «Consumidor final»);
- el desglose del ISV: los precios del taller ya incluyen el 15 %, así que la factura separa
  el importe gravado y el impuesto sin cambiar lo que paga el cliente;
- el total en letras.

Una factura emitida no se borra: si se anula el pago, la factura queda marcada como anulada.

Los datos del emisor y el talonario que trae la base son de EJEMPLO: antes de facturar de verdad,
cambie EMISOR por los datos del RTN del taller y registre el CAI que autorice el SAR (Facturación SAR).
"""

import re
import sqlite3
from datetime import date, datetime

from fastapi import HTTPException

from configuracion import NOMBRE_TALLER

# Datos del obligado tributario (de ejemplo: cámbielos por los reales)
EMISOR = {
    "razon_social": f"{NOMBRE_TALLER}, S. de R.L.",
    "nombre_comercial": NOMBRE_TALLER,
    "rtn": "08019026123457",
    "direccion": "Colonia Palmira, Avenida República de Chile, Tegucigalpa, M.D.C., Francisco Morazán",
    "telefono": "2231-4567",
    "correo": "facturacion@tallergodoy.example",
}
TASA_ISV = 0.15
LEYENDA = "La factura es beneficio de todos. ¡Exíjala!"
COPIAS = "Original: Cliente · Copia: Obligado tributario emisor"

CAI = re.compile(r"^[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{2}$")
CODIGO = re.compile(r"^[A-Z0-9-]{4,20}$")


def dinero(valor: float) -> str:
    return f"L {valor:,.2f}"


def fecha_corta(texto: str) -> str:
    """«2027-05-31» → «31/05/2027»."""
    return date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")


def numero_fiscal(talonario: dict | sqlite3.Row, correlativo: int) -> str:
    return f"{talonario['establecimiento']}-{talonario['punto_emision']}-{talonario['tipo_documento']}-{correlativo:08d}"


def desglose_isv(total: float) -> tuple[float, float]:
    """Importe gravado y ISV de un total que ya incluye el 15 %."""
    gravado = round(total / (1 + TASA_ISV), 2)
    return gravado, round(total - gravado, 2)


# ---------- Total en letras ----------
_UNIDADES = ("", "UN", "DOS", "TRES", "CUATRO", "CINCO", "SEIS", "SIETE", "OCHO", "NUEVE", "DIEZ", "ONCE", "DOCE",
             "TRECE", "CATORCE", "QUINCE", "DIECISÉIS", "DIECISIETE", "DIECIOCHO", "DIECINUEVE", "VEINTE",
             "VEINTIÚN", "VEINTIDÓS", "VEINTITRÉS", "VEINTICUATRO", "VEINTICINCO", "VEINTISÉIS", "VEINTISIETE",
             "VEINTIOCHO", "VEINTINUEVE")
_DECENAS = ("", "", "", "TREINTA", "CUARENTA", "CINCUENTA", "SESENTA", "SETENTA", "OCHENTA", "NOVENTA")
_CENTENAS = ("", "CIENTO", "DOSCIENTOS", "TRESCIENTOS", "CUATROCIENTOS", "QUINIENTOS", "SEISCIENTOS",
             "SETECIENTOS", "OCHOCIENTOS", "NOVECIENTOS")


def _hasta_mil(n: int) -> str:
    if n == 100:
        return "CIEN"
    centena, resto = divmod(n, 100)
    partes = [_CENTENAS[centena]] if centena else []
    if resto < 30:
        partes.append(_UNIDADES[resto])
    else:
        decena, unidad = divmod(resto, 10)
        partes.append(_DECENAS[decena] + (f" Y {_UNIDADES[unidad]}" if unidad else ""))
    return " ".join(p for p in partes if p)


def en_letras(valor: float) -> str:
    """1250.5 → «MIL DOSCIENTOS CINCUENTA LEMPIRAS CON 50/100»."""
    centavos = round(valor * 100)
    entero, centavos = divmod(centavos, 100)
    if entero == 0:
        texto = "CERO"
    else:
        millones, resto = divmod(entero, 1_000_000)
        miles, unidades = divmod(resto, 1000)
        partes = []
        if millones:
            partes.append("UN MILLÓN" if millones == 1 else f"{_hasta_mil(millones)} MILLONES")
        if miles:
            partes.append("MIL" if miles == 1 else f"{_hasta_mil(miles)} MIL")
        if unidades:
            partes.append(_hasta_mil(unidades))
        texto = " ".join(partes)
    moneda = "LEMPIRA" if entero == 1 else "LEMPIRAS"
    return f"{texto} {moneda} CON {centavos:02d}/100"


class RepositorioFacturacion:
    """El talonario autorizado y las facturas emitidas."""

    def __init__(self, con: sqlite3.Connection):
        self.con = con

    # ---------- Talonario ----------
    def talonario(self) -> dict | None:
        fila = self.con.execute(
            "SELECT t.*, (SELECT COUNT(*) FROM facturas_sar f WHERE f.talonario_id = t.id) AS emitidas "
            "FROM talonarios_sar t WHERE t.activo = 1 ORDER BY t.id DESC LIMIT 1"
        ).fetchone()
        return dict(fila) if fila else None

    def talonarios(self) -> list[dict]:
        filas = self.con.execute(
            "SELECT t.*, (SELECT COUNT(*) FROM facturas_sar f WHERE f.talonario_id = t.id) AS emitidas "
            "FROM talonarios_sar t ORDER BY t.id DESC"
        ).fetchall()
        return [self._con_estado(dict(f)) for f in filas]

    @staticmethod
    def _con_estado(t: dict) -> dict:
        t["desde"] = numero_fiscal(t, t["rango_inicial"])
        t["hasta"] = numero_fiscal(t, t["rango_final"])
        t["restantes"] = t["rango_final"] - t["siguiente"] + 1
        t["vencido"] = date.fromisoformat(t["fecha_limite"]) < date.today()
        t["dias_para_vencer"] = (date.fromisoformat(t["fecha_limite"]) - date.today()).days
        t["agotado"] = t["restantes"] <= 0
        return t

    def resumen(self) -> dict:
        actual = self.talonario()
        mes = date.today().isoformat()[:7]
        fila = self.con.execute(
            "SELECT COUNT(*) AS emitidas, COALESCE(SUM(total), 0) AS total, COALESCE(SUM(isv_15), 0) AS isv, "
            "COALESCE(SUM(descuento), 0) AS descuentos FROM facturas_sar WHERE anulada = 0 AND substr(fecha, 1, 7) = ?",
            (mes,),
        ).fetchone()
        return {
            "emisor": EMISOR, "tasa_isv": TASA_ISV,
            "talonario": self._con_estado(actual) if actual else None,
            "talonarios": self.talonarios(),
            "mes": {k: round(fila[k], 2) if k != "emitidas" else fila[k] for k in fila.keys()},
        }

    def registrar_talonario(self, datos: dict, usuario: str) -> dict:
        """Un CAI nuevo (cuando se acaba el rango o vence el anterior): desde ahí se factura con él."""
        cai = datos["cai"].strip().upper()
        if not CAI.match(cai):
            raise HTTPException(status_code=400, detail="El CAI tiene 37 caracteres: seis grupos de letras A-F y números, como 3F7A1C-9B2E4D-6A8F0B-1C3D5E-7F9A2B-4C")
        if self.con.execute("SELECT 1 FROM talonarios_sar WHERE cai = ?", (cai,)).fetchone():
            raise HTTPException(status_code=400, detail="Ese CAI ya está registrado")
        if datos["rango_final"] < datos["rango_inicial"]:
            raise HTTPException(status_code=400, detail="El rango final no puede ser menor que el inicial")
        if date.fromisoformat(datos["fecha_limite"]) < date.today():
            raise HTTPException(status_code=400, detail="La fecha límite de emisión ya pasó")
        prefijo = (datos["establecimiento"], datos["punto_emision"], datos["tipo_documento"])
        # Los números no se repiten: el rango nuevo empieza después del último que se usó con el mismo prefijo
        usado = self.con.execute(
            "SELECT MAX(siguiente - 1) FROM talonarios_sar WHERE establecimiento = ? AND punto_emision = ? AND tipo_documento = ?",
            prefijo,
        ).fetchone()[0]
        if usado and datos["rango_inicial"] <= usado:
            raise HTTPException(status_code=400, detail=f"El rango debe empezar después del último número usado ({usado:08d})")
        self.con.execute("UPDATE talonarios_sar SET activo = 0")
        cursor = self.con.execute(
            "INSERT INTO talonarios_sar (cai, establecimiento, punto_emision, tipo_documento, rango_inicial, rango_final, "
            "siguiente, fecha_autorizacion, fecha_limite, registrado_por) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cai, *prefijo, datos["rango_inicial"], datos["rango_final"], datos["rango_inicial"],
             datos["fecha_autorizacion"], datos["fecha_limite"], usuario),
        )
        fila = self.con.execute("SELECT t.*, 0 AS emitidas FROM talonarios_sar t WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return self._con_estado(dict(fila))

    # ---------- Facturas ----------
    def emitir(self, *, cliente_nombre: str, cliente_rtn: str | None, descripcion: str, subtotal: float,
               descuento: float = 0, codigo: str | None = None, pago_id: int | None = None,
               venta_id: int | None = None, orden_id: int | None = None, fecha: str | None = None) -> dict:
        """Toma el siguiente número del talonario vigente y guarda la factura con el ISV desglosado."""
        t = self.talonario()
        if t is None:
            raise HTTPException(status_code=400, detail="No hay un talonario (CAI) vigente: la administración debe registrarlo en Facturación SAR")
        if date.fromisoformat(t["fecha_limite"]) < date.today():
            raise HTTPException(
                status_code=400,
                detail=f"No se puede facturar: el CAI venció el {fecha_corta(t['fecha_limite'])}. Registre el nuevo en Facturación SAR",
            )
        if t["siguiente"] > t["rango_final"]:
            raise HTTPException(status_code=400, detail="Se acabó el rango de facturas autorizado: registre un CAI nuevo en Facturación SAR")
        total = round(subtotal - descuento, 2)
        gravado, isv = desglose_isv(total)
        numero = numero_fiscal(t, t["siguiente"])
        ocupado = self.con.execute(
            "UPDATE talonarios_sar SET siguiente = siguiente + 1 WHERE id = ? AND siguiente = ?", (t["id"], t["siguiente"])
        ).rowcount
        if not ocupado:  # otra caja tomó el número al mismo tiempo
            raise HTTPException(status_code=409, detail="Otra factura tomó ese número; intente de nuevo")
        self.con.execute(
            "INSERT INTO facturas_sar (numero, talonario_id, pago_id, venta_id, orden_id, cliente_nombre, cliente_rtn, "
            "descripcion, subtotal, descuento, gravado_15, isv_15, total, codigo_descuento, fecha) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (numero, t["id"], pago_id, venta_id, orden_id, cliente_nombre.strip() or "Consumidor final", cliente_rtn or None,
             descripcion, round(subtotal, 2), round(descuento, 2), gravado, isv, total, codigo,
             fecha or datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        return self.obtener(numero)

    CONSULTA = (
        "SELECT f.*, t.cai, t.establecimiento, t.punto_emision, t.tipo_documento, t.rango_inicial, t.rango_final, "
        "t.fecha_limite, t.fecha_autorizacion FROM facturas_sar f JOIN talonarios_sar t ON t.id = f.talonario_id"
    )

    def _completa(self, fila) -> dict | None:
        if fila is None:
            return None
        f = dict(fila)
        f["rango_desde"] = numero_fiscal(f, f["rango_inicial"])
        f["rango_hasta"] = numero_fiscal(f, f["rango_final"])
        f["total_letras"] = en_letras(f["total"])
        f["pdf"] = f"/pagos/{f['pago_id']}/pdf" if f["pago_id"] else f"/ventas/{f['venta_id']}/pdf" if f["venta_id"] else None
        return f

    def obtener(self, numero: str) -> dict:
        f = self._completa(self.con.execute(self.CONSULTA + " WHERE f.numero = ?", (numero,)).fetchone())
        if f is None:
            raise HTTPException(status_code=404, detail="Factura no encontrada")
        return f

    def de_pago(self, pago_id: int) -> dict | None:
        return self._completa(self.con.execute(self.CONSULTA + " WHERE f.pago_id = ?", (pago_id,)).fetchone())

    def de_venta(self, venta_id: int) -> dict | None:
        return self._completa(self.con.execute(self.CONSULTA + " WHERE f.venta_id = ?", (venta_id,)).fetchone())

    def listar(self) -> list[dict]:
        filas = self.con.execute(self.CONSULTA + " ORDER BY f.fecha DESC, f.id DESC").fetchall()
        return [self._completa(f) for f in filas]

    def anular_de_pago(self, pago_id: int, motivo: str) -> None:
        """La factura no se borra: queda anulada, con su número, para que el correlativo no tenga huecos."""
        self.con.execute(
            "UPDATE facturas_sar SET anulada = 1, anulada_en = datetime('now', 'localtime'), motivo_anulacion = ? "
            "WHERE pago_id = ?",
            (motivo, pago_id),
        )


class RepositorioDescuento:
    """Códigos de descuento: se crean en la administración y se canjean una sola vez al cobrar."""

    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def listar(self) -> list[dict]:
        filas = self.con.execute("SELECT * FROM codigos_descuento ORDER BY COALESCE(usado_en, creado_en) DESC, id DESC").fetchall()
        return [self._con_estado(dict(f)) for f in filas]

    @staticmethod
    def _con_estado(c: dict) -> dict:
        if c["usado_en"]:
            c["estado"] = "usado"
        elif c["vence"] and date.fromisoformat(c["vence"]) < date.today():
            c["estado"] = "vencido"
        else:
            c["estado"] = "disponible"
        c["texto_valor"] = f"{c['valor']:g} %" if c["tipo"] == "porcentaje" else dinero(c["valor"])
        return c

    def crear(self, datos: dict, usuario: str) -> dict:
        codigo = datos["codigo"].strip().upper()
        if not CODIGO.match(codigo):
            raise HTTPException(status_code=400, detail="El código lleva de 4 a 20 letras, números o guiones")
        if datos["tipo"] == "porcentaje" and datos["valor"] > 100:
            raise HTTPException(status_code=400, detail="Un porcentaje no puede pasar de 100")
        if self.con.execute("SELECT 1 FROM codigos_descuento WHERE codigo = ?", (codigo,)).fetchone():
            raise HTTPException(status_code=400, detail=f"Ya existe el código {codigo}")
        cursor = self.con.execute(
            "INSERT INTO codigos_descuento (codigo, descripcion, tipo, valor, vence, creado_por) VALUES (?, ?, ?, ?, ?, ?)",
            (codigo, datos.get("descripcion"), datos["tipo"], datos["valor"], datos.get("vence"), usuario),
        )
        return self.obtener(cursor.lastrowid)

    def obtener(self, codigo_id: int) -> dict:
        fila = self.con.execute("SELECT * FROM codigos_descuento WHERE id = ?", (codigo_id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail="Código no encontrado")
        return self._con_estado(dict(fila))

    def eliminar(self, codigo_id: int) -> None:
        if self.obtener(codigo_id)["usado_en"]:
            raise HTTPException(status_code=400, detail="Un código ya canjeado no se borra: queda en el historial")
        self.con.execute("DELETE FROM codigos_descuento WHERE id = ?", (codigo_id,))

    def verificar(self, codigo: str) -> dict:
        """Revisa que el código exista, no esté vencido y no se haya usado. Si falla, dice por qué."""
        codigo = (codigo or "").strip().upper()
        fila = self.con.execute("SELECT * FROM codigos_descuento WHERE codigo = ?", (codigo,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail=f"El código {codigo or '(vacío)'} no existe")
        c = self._con_estado(dict(fila))
        if c["estado"] == "usado":
            donde = f" en la factura {c['factura']}" if c["factura"] else ""
            raise HTTPException(
                status_code=400,
                detail=f"El código {codigo} ya fue usado el {fecha_corta(c['usado_en'])}{donde}. Cada código se canjea una sola vez",
            )
        if c["estado"] == "vencido":
            raise HTTPException(status_code=400, detail=f"El código {codigo} venció el {fecha_corta(c['vence'])}")
        return c

    @staticmethod
    def calcular(c: dict, base: float, tope: float) -> float:
        """El descuento sobre `base` (un % o un monto fijo), sin pasar de `tope`."""
        descuento = base * c["valor"] / 100 if c["tipo"] == "porcentaje" else c["valor"]
        return round(max(0, min(descuento, tope)), 2)

    def canjear(self, codigo: str, *, base: float, tope: float, usuario: str, orden_id: int | None = None) -> tuple[dict, float]:
        """Marca el código como usado y devuelve cuánto descuenta. Si dos cajas lo usan a la vez, solo una lo logra."""
        c = self.verificar(codigo)
        descuento = self.calcular(c, base, tope)
        if descuento <= 0:
            raise HTTPException(status_code=400, detail="No hay saldo al que aplicarle el descuento")
        usado = self.con.execute(
            "UPDATE codigos_descuento SET usado_en = datetime('now', 'localtime'), usado_por = ?, orden_id = ?, "
            "monto_descontado = ? WHERE id = ? AND usado_en IS NULL",
            (usuario, orden_id, descuento, c["id"]),
        ).rowcount
        if not usado:
            raise HTTPException(status_code=400, detail=f"El código {c['codigo']} ya fue usado. Cada código se canjea una sola vez")
        return c, descuento

    def anotar_factura(self, codigo_id: int, factura: str, pago_id: int | None = None, venta_id: int | None = None) -> None:
        self.con.execute(
            "UPDATE codigos_descuento SET factura = ?, pago_id = ?, venta_id = ? WHERE id = ?",
            (factura, pago_id, venta_id, codigo_id),
        )

    def liberar_de_pago(self, pago_id: int) -> str | None:
        """Si se anula el pago, el código vuelve a quedar disponible (el cliente no llegó a usarlo)."""
        fila = self.con.execute("SELECT codigo FROM codigos_descuento WHERE pago_id = ?", (pago_id,)).fetchone()
        self.con.execute(
            "UPDATE codigos_descuento SET usado_en = NULL, usado_por = NULL, orden_id = NULL, pago_id = NULL, "
            "monto_descontado = NULL, factura = NULL WHERE pago_id = ?",
            (pago_id,),
        )
        return fila["codigo"] if fila else None
