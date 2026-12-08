"""Planilla: lo que el taller le paga cada mes a su personal.

Cada empleado gana un sueldo base según su puesto, más una comisión por lo que hizo en el mes.
Al sueldo base se le descuentan las cuotas de ley (IHSS y RAP). Los montos están en lempiras.
"""

import re
import sqlite3
from datetime import date, datetime

from fastapi import HTTPException

from creditos import nivel_de
from pdf import boleta_pdf

# ---------- Tasas de pago ----------
# Sueldo base mensual por puesto
SUELDO_BASE = {"administrador": 25000.0, "recepcion": 14000.0, "auxiliar": 12000.0}
# Los mecánicos ganan según su nivel; quien es solo ayudante tiene su propio sueldo
SUELDO_MECANICO = {"Aprendiz": 11000.0, "Técnico": 14500.0, "Maestro": 18000.0}
SUELDO_AYUDANTE = 10000.0

COMISION_LIDER = 0.12  # de la mano de obra de los proyectos entregados en el mes que dirigió
COMISION_ACOMPANANTE = 0.06  # de la mano de obra de los proyectos entregados en el mes en que acompañó
COMISION_RECEPCION = 0.01  # de lo que cobró en el mes (pagos, anticipos y ventas que registró)
PAGO_POR_TRASLADO = 100.0  # por cada traslado o entrega que el auxiliar terminó en el mes

IHSS = 0.035  # cuota del empleado al Seguro Social, sobre el sueldo base
RAP = 0.015  # aporte al Régimen de Aportaciones Privadas, sobre el sueldo base

PUESTOS = {"administrador": "Administración", "recepcion": "Recepción (caja)", "auxiliar": "Auxiliar de operaciones y traslado"}
# Rango de trabajo: así se agrupa la planilla en pantalla, en el Excel y en el PDF
RANGOS = {"administracion": "Administración", "recepcion": "Recepción y caja", "auxiliar": "Operaciones y traslado",
          "mecanico": "Mecánicos", "ayudante": "Ayudantes de mecánico"}
METODOS = {"efectivo": "Efectivo", "transferencia": "Transferencia", "cheque": "Cheque"}
PERIODO = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")


def tasas() -> dict:
    """Las tasas, para mostrarlas en pantalla y en la ayuda."""
    return {
        "sueldo_base": SUELDO_BASE, "sueldo_mecanico": SUELDO_MECANICO, "sueldo_ayudante": SUELDO_AYUDANTE,
        "comision_lider": COMISION_LIDER, "comision_acompanante": COMISION_ACOMPANANTE,
        "comision_recepcion": COMISION_RECEPCION, "pago_por_traslado": PAGO_POR_TRASLADO, "ihss": IHSS, "rap": RAP,
    }


def nombre_periodo(periodo: str) -> str:
    anio, mes = periodo.split("-")
    return f"{MESES[int(mes) - 1].capitalize()} {anio}"


def validar_periodo(periodo: str) -> str:
    if not PERIODO.match(periodo or ""):
        raise HTTPException(status_code=400, detail="El mes va como AAAA-MM, por ejemplo 2026-12")
    if periodo > date.today().strftime("%Y-%m"):
        raise HTTPException(status_code=400, detail="No se puede pagar un mes que todavía no empieza")
    return periodo


def _dinero(valor: float) -> str:
    return f"L {valor:,.2f}"


def _proyectos(n: int) -> str:
    return f"{n} proyecto" if n == 1 else f"{n} proyectos"


def _porcentaje(tasa: float) -> str:
    return f"{tasa * 100:g} %"


class RepositorioPlanilla:
    def __init__(self, con: sqlite3.Connection):
        self.con = con

    # ---------- Cálculo ----------
    def _mano_de_obra(self, periodo: str, mecanico_id: int, como_lider: bool) -> tuple[float, int]:
        if como_lider:
            consulta = ("SELECT COALESCE(SUM(o.mano_obra), 0), COUNT(*) FROM ordenes_servicio o "
                        "WHERE o.mecanico_id = ? AND o.estado = 'entregado' AND substr(o.fecha_entrega, 1, 7) = ?")
        else:
            consulta = ("SELECT COALESCE(SUM(o.mano_obra), 0), COUNT(*) FROM equipo_orden e "
                        "JOIN ordenes_servicio o ON o.id = e.orden_id "
                        "WHERE e.mecanico_id = ? AND o.estado = 'entregado' AND substr(o.fecha_entrega, 1, 7) = ?")
        total, cantidad = self.con.execute(consulta, (mecanico_id, periodo)).fetchone()
        return round(total, 2), cantidad

    def _calcular_mecanico(self, periodo: str, m: sqlite3.Row) -> dict:
        nivel = nivel_de(m["creditos"])["nombre"]
        base = SUELDO_AYUDANTE if m["solo_ayudante"] else SUELDO_MECANICO[nivel]
        lider, n_lider = self._mano_de_obra(periodo, m["id"], True)
        equipo, n_equipo = self._mano_de_obra(periodo, m["id"], False)
        detalle = []
        if n_lider:
            detalle.append(f"{_porcentaje(COMISION_LIDER)} de {_dinero(lider)} de mano de obra como líder ({_proyectos(n_lider)})")
        if n_equipo:
            detalle.append(f"{_porcentaje(COMISION_ACOMPANANTE)} de {_dinero(equipo)} de mano de obra como acompañante ({_proyectos(n_equipo)})")
        return {
            "tipo": "mecanico", "empleado_id": m["id"], "nombre": m["nombre"],
            "rango": "ayudante" if m["solo_ayudante"] else "mecanico",
            "puesto": f"Ayudante de mecánico · {nivel}" if m["solo_ayudante"] else f"Mecánico {nivel}",
            "sueldo_base": base, "comision": round(lider * COMISION_LIDER + equipo * COMISION_ACOMPANANTE, 2),
            "detalle_comision": "; ".join(detalle) or "Sin proyectos entregados en el mes",
        }

    def _calcular_usuario(self, periodo: str, u: sqlite3.Row) -> dict:
        comision, detalle = 0.0, "Solo sueldo base"
        if u["rol"] == "recepcion":
            cobrado = self.con.execute(
                "SELECT (SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE registrado_por = :u AND substr(fecha, 1, 7) = :p)"
                " + (SELECT COALESCE(SUM(total), 0) FROM ventas WHERE registrado_por = :u AND substr(fecha, 1, 7) = :p)",
                {"u": u["username"], "p": periodo},
            ).fetchone()[0]
            comision = round(cobrado * COMISION_RECEPCION, 2)
            detalle = f"{_porcentaje(COMISION_RECEPCION)} de {_dinero(cobrado)} cobrados en el mes"
        elif u["rol"] == "auxiliar":
            hechos = self.con.execute(
                "SELECT COUNT(*) FROM tareas WHERE asignado_a = ? AND estado = 'realizada' AND substr(realizada_en, 1, 7) = ?",
                (u["id"], periodo),
            ).fetchone()[0]
            comision = hechos * PAGO_POR_TRASLADO
            detalle = f"{hechos} {'traslado o entrega terminada' if hechos == 1 else 'traslados o entregas terminados'} × {_dinero(PAGO_POR_TRASLADO)}"
        return {
            "tipo": "usuario", "empleado_id": u["id"], "nombre": u["nombre"] or u["username"],
            "rango": "administracion" if u["rol"] == "administrador" else u["rol"],
            "puesto": PUESTOS[u["rol"]], "sueldo_base": SUELDO_BASE[u["rol"]], "comision": comision,
            "detalle_comision": detalle,
        }

    @staticmethod
    def _con_descuentos(fila: dict, bono: float = 0) -> dict:
        ihss = round(fila["sueldo_base"] * IHSS, 2)
        rap = round(fila["sueldo_base"] * RAP, 2)
        total = round(fila["sueldo_base"] + fila["comision"] + bono - ihss - rap, 2)
        return {**fila, "bono": bono, "ihss": ihss, "rap": rap, "total": total}

    def _calcular(self, periodo: str, tipo: str, empleado_id: int) -> dict:
        if tipo == "mecanico":
            fila = self.con.execute("SELECT * FROM mecanicos WHERE id = ?", (empleado_id,)).fetchone()
            if fila is None:
                raise HTTPException(status_code=404, detail="Mecánico no encontrado")
            return self._con_descuentos(self._calcular_mecanico(periodo, fila))
        fila = self.con.execute(
            "SELECT * FROM usuarios WHERE id = ? AND rol IN ('administrador', 'recepcion', 'auxiliar')", (empleado_id,)
        ).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail="Empleado no encontrado")
        return self._con_descuentos(self._calcular_usuario(periodo, fila))

    def planilla(self, periodo: str) -> dict:
        """Cada empleado con lo que le toca en el mes y, si ya se le pagó, su pago."""
        validar_periodo(periodo)
        pagos = {(p["tipo"], p["empleado_id"]): p for p in self.pagos(periodo)}
        filas = []
        for m in self.con.execute("SELECT * FROM mecanicos ORDER BY nombre"):
            if m["activo"] or ("mecanico", m["id"]) in pagos:
                filas.append(self._con_descuentos(self._calcular_mecanico(periodo, m)))
        for u in self.con.execute(
            "SELECT * FROM usuarios WHERE rol IN ('administrador', 'recepcion', 'auxiliar') ORDER BY rol, COALESCE(nombre, username)"
        ):
            filas.append(self._con_descuentos(self._calcular_usuario(periodo, u)))
        # Por rango (administración, recepción, traslado, mecánicos, ayudantes) y, adentro, de mayor a menor sueldo
        orden = list(RANGOS)
        filas.sort(key=lambda f: (orden.index(f["rango"]), -f["sueldo_base"], f["nombre"]))
        empleados = [{**f, "pago": pagos.get((f["tipo"], f["empleado_id"]))} for f in filas]
        pagado = sum(e["pago"]["total"] for e in empleados if e["pago"])
        pendiente = sum(e["total"] for e in empleados if not e["pago"])
        return {
            "periodo": periodo, "nombre": nombre_periodo(periodo), "empleados": empleados,
            "pagados": sum(1 for e in empleados if e["pago"]), "pendientes": sum(1 for e in empleados if not e["pago"]),
            "total_pagado": round(pagado, 2), "total_pendiente": round(pendiente, 2), "tasas": tasas(),
        }

    # ---------- Pagos ----------
    CONSULTA = (
        "SELECT id, periodo, CASE WHEN mecanico_id IS NOT NULL THEN 'mecanico' ELSE 'usuario' END AS tipo, "
        "COALESCE(mecanico_id, usuario_id) AS empleado_id, empleado, puesto, sueldo_base, comision, detalle_comision, "
        "bono, ihss, rap, total, metodo, referencia, nota, pagado_por, fecha FROM pagos_personal"
    )

    def pagos(self, periodo: str | None = None) -> list[dict]:
        donde, valores = (" WHERE periodo = ?", (periodo,)) if periodo else ("", ())
        filas = self.con.execute(self.CONSULTA + donde + " ORDER BY fecha DESC, id DESC", valores).fetchall()
        return [{**dict(f), "numero": f"PL-{f['id']:06d}"} for f in filas]

    def obtener(self, pago_id: int) -> dict:
        fila = self.con.execute(self.CONSULTA + " WHERE id = ?", (pago_id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail="Pago no encontrado")
        return {**dict(fila), "numero": f"PL-{fila['id']:06d}"}

    def pagar(self, datos: dict, pagado_por: str) -> dict:
        periodo = validar_periodo(datos["periodo"])
        fila = self._con_descuentos(self._calcular(periodo, datos["tipo"], datos["empleado_id"]), datos.get("bono") or 0)
        columna = "mecanico_id" if datos["tipo"] == "mecanico" else "usuario_id"
        if self.con.execute(f"SELECT 1 FROM pagos_personal WHERE periodo = ? AND {columna} = ?",
                            (periodo, datos["empleado_id"])).fetchone():
            raise HTTPException(status_code=400, detail=f"A {fila['nombre']} ya se le pagó {nombre_periodo(periodo).lower()}")
        cursor = self.con.execute(
            f"""INSERT INTO pagos_personal (periodo, {columna}, empleado, puesto, sueldo_base, comision, detalle_comision,
                bono, ihss, rap, total, metodo, referencia, nota, pagado_por, fecha)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (periodo, datos["empleado_id"], fila["nombre"], fila["puesto"], fila["sueldo_base"], fila["comision"],
             fila["detalle_comision"], fila["bono"], fila["ihss"], fila["rap"], fila["total"], datos["metodo"],
             datos.get("referencia"), datos.get("nota"), pagado_por, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        self.guardar_pdf(cursor.lastrowid)
        return self.obtener(cursor.lastrowid)

    def guardar_pdf(self, pago_id: int) -> None:
        pago = self.obtener(pago_id)
        contenido = boleta_pdf({**pago, "mes": nombre_periodo(pago["periodo"]), "metodo": METODOS[pago["metodo"]],
                                "tasa_ihss": _porcentaje(IHSS), "tasa_rap": _porcentaje(RAP)})
        self.con.execute("UPDATE pagos_personal SET pdf = ? WHERE id = ?", (contenido, pago_id))

    def pdf(self, pago_id: int) -> bytes:
        self.obtener(pago_id)
        return self.con.execute("SELECT pdf FROM pagos_personal WHERE id = ?", (pago_id,)).fetchone()[0]

    def anular(self, pago_id: int) -> None:
        self.obtener(pago_id)
        self.con.execute("DELETE FROM pagos_personal WHERE id = ?", (pago_id,))

    def filas_del_mes(self, periodo: str) -> tuple[list[list], list[list]]:
        """Filas para el Excel y el PDF del mes: cada empleado, pagado o pendiente, y los totales."""
        datos = self.planilla(periodo)
        filas = []
        for e in datos["empleados"]:
            p = e["pago"] or e
            filas.append([
                e["pago"]["numero"] if e["pago"] else "—", e["nombre"], e["puesto"], p["sueldo_base"], p["comision"],
                p["bono"], p["ihss"], p["rap"], p["total"], "Pagado" if e["pago"] else "Pendiente",
                METODOS[e["pago"]["metodo"]] if e["pago"] else "", e["pago"]["fecha"] if e["pago"] else "",
                e["pago"]["pagado_por"] if e["pago"] else "", p["detalle_comision"],
            ])
        pie = []
        for rango, nombre in RANGOS.items():
            del_rango = [e for e in datos["empleados"] if e["rango"] == rango]
            if del_rango:
                neto = round(sum((e["pago"] or e)["total"] for e in del_rango), 2)
                pie.append(["", f"Subtotal {nombre.lower()}", "", "", "", "", "", "", neto,
                            f"{len(del_rango)} {'persona' if len(del_rango) == 1 else 'personas'}"])
        pie += [
            ["", "Total pagado", "", "", "", "", "", "", datos["total_pagado"], f"{datos['pagados']} pagados"],
            ["", "Total pendiente", "", "", "", "", "", "", datos["total_pendiente"], f"{datos['pendientes']} pendientes"],
        ]
        return filas, pie
