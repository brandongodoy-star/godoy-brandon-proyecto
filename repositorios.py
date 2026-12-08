import sqlite3
from datetime import date
from urllib.parse import quote

from fastapi import HTTPException

from configuracion import NOMBRE_TALLER, correo_del_taller
from excel import hoja_xlsx
from facturacion import EMISOR, RepositorioDescuento, RepositorioFacturacion
from gamas import clasificar
from pdf import (
    cierre_pdf,
    cobros_pdf,
    comprobante_pdf,
    PAGO_EMPRESA,
    dano_pdf,
    factura_pdf,
    factura_sar_pdf,
    pago_pedido_pdf,
    pedido_pdf,
    reporte_pdf,
)

from creditos import (
    NOMBRE_CALIFICACION,
    NOMBRE_CATEGORIA,
    nivel_de,
    puede_trabajar,
    puntos_de_miembro,
    puntos_por,
)

ESTADOS_ORDEN = ("recibido", "en reparacion", "listo", "entregado")
ESTADOS_EDITABLES = ("recibido", "en reparacion")

# Total (mano de obra + repuestos, menos el código de descuento si se canjeó uno) y lo pagado
# de la orden «o», para usar dentro de un SELECT
DESCUENTO_ORDEN = "COALESCE((SELECT SUM(cd.monto_descontado) FROM codigos_descuento cd WHERE cd.orden_id = o.id), 0)"
TOTAL_ORDEN = f"""(o.mano_obra + COALESCE((
    SELECT SUM(d.cantidad * r.precio) FROM detalle_orden d JOIN repuestos r ON r.id = d.repuesto_id
    WHERE d.orden_id = o.id), 0) - {DESCUENTO_ORDEN})"""
PAGADO_ORDEN = "COALESCE((SELECT SUM(p.monto) FROM pagos p WHERE p.orden_id = o.id), 0)"

# Datos de quien paga y del método, iguales en pagos de proyectos y en ventas de repuestos
COLUMNAS_PAGADOR = (
    "metodo", "referencia", "pagador_nombres", "pagador_apellidos", "pagador_identidad", "pagador_correo",
    "tarjeta_marca", "tarjeta_ultimos4", "tarjeta_titular", "autorizacion", "banco",
)
# Columnas de un pago sin el PDF (que pesa); el comprobante se pide aparte
COLUMNAS_PAGO = ("id", "orden_id", "monto", "tipo", "registrado_por", "fecha", *COLUMNAS_PAGADOR)
# Número de la factura del SAR y descuento del código, para agregar al SELECT de un pago «p» o una venta «x»
FACTURA_DE_PAGO = (
    "(SELECT f.numero FROM facturas_sar f WHERE f.pago_id = p.id) AS numero_factura, "
    "COALESCE((SELECT f.descuento FROM facturas_sar f WHERE f.pago_id = p.id), 0) AS descuento"
)
FACTURA_DE_VENTA = (
    "(SELECT f.numero FROM facturas_sar f WHERE f.venta_id = x.id) AS numero_factura, "
    "COALESCE((SELECT f.descuento FROM facturas_sar f WHERE f.venta_id = x.id), 0) AS descuento"
)
METODOS = {"efectivo": "Efectivo", "tarjeta": "Tarjeta", "transferencia": "Transferencia"}


def meses_completos(desde: date, hasta: date) -> int:
    """Meses completos entre dos fechas: del 7 de octubre al 7 de noviembre es 1 mes."""
    return (hasta.year - desde.year) * 12 + hasta.month - desde.month - (1 if hasta.day < desde.day else 0)


def dinero(valor: float) -> str:
    return f"L {valor:,.2f}"


def forma_de_pago(c: dict) -> list[tuple[str, str]]:
    """Filas de «Forma de pago» del comprobante: de la tarjeta, solo la marca y los últimos 4 dígitos."""
    filas = [("Método", METODOS.get(c["metodo"], c["metodo"]))]
    if c["metodo"] == "tarjeta":
        filas.append(("Tarjeta", f"{c['tarjeta_marca'] or 'Tarjeta'} terminada en {c['tarjeta_ultimos4'] or '----'}"))
        if c.get("tarjeta_titular"):
            filas.append(("Titular", c["tarjeta_titular"]))
        filas.append(("Autorización", c.get("autorizacion") or "—"))
    elif c["metodo"] == "transferencia":
        filas += [("Banco", c.get("banco") or "—"), ("Referencia", c.get("referencia") or "—")]
    elif c.get("referencia"):
        filas.append(("Referencia", c["referencia"]))
    return filas


def nombre_pagador(c: dict) -> str:
    return " ".join(p for p in (c.get("pagador_nombres"), c.get("pagador_apellidos")) if p) or "—"


def pdf_factura_sar(factura: dict, cobro: dict, referencia: list[tuple[str, str]], cantidad: int = 1,
                    precio: float | None = None) -> bytes:
    """La factura con el formato del SAR: emisor, CAI, número, cliente, detalle, ISV, total en letras y rango."""
    unitario = precio if precio is not None else factura["subtotal"]
    return factura_sar_pdf({
        **factura,
        "emisor": EMISOR,
        "identidad": cobro.get("pagador_identidad"),
        "correo": cobro.get("pagador_correo"),
        "lineas": [[factura["descripcion"], str(cantidad), dinero(unitario), dinero(factura["descuento"]), dinero(factura["total"])]],
        "forma": forma_de_pago(cobro),
        "referencia": referencia,
        "registrado_por": cobro.get("registrado_por"),
    })


class RepositorioBase:
    """Operaciones comunes sobre una tabla. Cada repositorio hijo indica su tabla y columnas.

    Recibe la conexión abierta, así todo lo que se haga con ella queda en una sola transacción.
    """

    tabla = ""
    columnas: tuple[str, ...] = ()
    no_encontrado = "Registro no encontrado"

    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def obtener_todos(self, **filtros) -> list[dict]:
        """Lista la tabla; los filtros con valor None se ignoran. Sus nombres vienen del código."""
        filtros = {campo: valor for campo, valor in filtros.items() if valor is not None}
        where = " AND ".join(f"{campo} = ?" for campo in filtros)
        consulta = f"SELECT * FROM {self.tabla}" + (f" WHERE {where}" if where else "")
        filas = self.con.execute(consulta + " ORDER BY id", list(filtros.values())).fetchall()
        return [dict(fila) for fila in filas]

    def obtener_por_id(self, registro_id: int) -> dict:
        fila = self.con.execute(
            f"SELECT * FROM {self.tabla} WHERE id = ?", (registro_id,)
        ).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        return dict(fila)

    def crear(self, datos: dict) -> dict:
        campos = [campo for campo in self.columnas if campo in datos]
        cursor = self.con.execute(
            f"INSERT INTO {self.tabla} ({', '.join(campos)}) "
            f"VALUES ({', '.join('?' for _ in campos)})",
            [datos[campo] for campo in campos],
        )
        return self.obtener_por_id(cursor.lastrowid)

    def actualizar(self, registro_id: int, datos: dict) -> dict:
        self.obtener_por_id(registro_id)
        campos = [campo for campo in self.columnas if campo in datos]
        self.con.execute(
            f"UPDATE {self.tabla} SET {', '.join(f'{campo} = ?' for campo in campos)} WHERE id = ?",
            [*(datos[campo] for campo in campos), registro_id],
        )
        return self.obtener_por_id(registro_id)

    def eliminar(self, registro_id: int) -> None:
        self.obtener_por_id(registro_id)
        self.con.execute(f"DELETE FROM {self.tabla} WHERE id = ?", (registro_id,))


class RepositorioCliente(RepositorioBase):
    tabla = "clientes"
    columnas = ("nombre", "telefono", "direccion")
    no_encontrado = "Cliente no encontrado"


def con_gama(datos: dict) -> dict:
    """La gama no la elige nadie: sale de la marca, el modelo, el año y la clase de auto."""
    gama = clasificar(datos["marca"], datos["modelo"], datos["anio"], datos.get("transmision", "mecanica"))
    return {**datos, "categoria": gama["categoria"]}


class RepositorioVehiculo(RepositorioBase):
    tabla = "vehiculos"
    columnas = ("placa", "marca", "modelo", "anio", "cliente_id", "categoria", "transmision")
    no_encontrado = "Vehículo no encontrado"

    def crear(self, datos: dict) -> dict:
        RepositorioCliente(self.con).obtener_por_id(datos["cliente_id"])
        return super().crear(con_gama(datos))

    def actualizar(self, vehiculo_id: int, datos: dict) -> dict:
        RepositorioCliente(self.con).obtener_por_id(datos["cliente_id"])
        return super().actualizar(vehiculo_id, con_gama(datos))

    def historial(self, vehiculo_id: int) -> list[dict]:
        """Todos los proyectos que ha tenido el vehículo, con su costo y lo pagado."""
        self.obtener_por_id(vehiculo_id)
        filas = self.con.execute(
            f"""
            SELECT o.id, o.estado, o.fecha_ingreso, o.diagnostico, o.calificacion, l.nombre AS lider,
                   {TOTAL_ORDEN} AS total, {PAGADO_ORDEN} AS pagado
            FROM ordenes_servicio o JOIN mecanicos l ON l.id = o.mecanico_id
            WHERE o.vehiculo_id = ? ORDER BY o.fecha_ingreso DESC, o.id DESC
            """,
            (vehiculo_id,),
        ).fetchall()
        return [dict(fila) for fila in filas]


class RepositorioMecanico(RepositorioBase):
    tabla = "mecanicos"
    # Los créditos no se editan como un dato más: cambian con las calificaciones y los ajustes
    columnas = (
        "nombre", "especialidad", "activo", "telefono", "correo", "fecha_contratacion", "taller_id", "solo_ayudante"
    )
    no_encontrado = "Mecánico no encontrado"

    def crear(self, datos: dict) -> dict:
        self._validar_taller(datos)
        return super().crear(datos)

    def actualizar(self, mecanico_id: int, datos: dict) -> dict:
        self._validar_taller(datos)
        return super().actualizar(mecanico_id, datos)

    def _validar_taller(self, datos: dict) -> None:
        if datos.get("taller_id") is not None:
            RepositorioTaller(self.con).obtener_por_id(datos["taller_id"])

    def sumar_creditos(self, mecanico_id: int, orden_id: int | None, puntos: int, motivo: str) -> int:
        """Suma (o resta) créditos y deja la línea en el historial. Devuelve los créditos nuevos."""
        mecanico = self.obtener_por_id(mecanico_id)
        # Los créditos nunca bajan de 0; en el historial queda lo que de verdad cambió
        nuevos = max(0, mecanico["creditos"] + puntos)
        self.con.execute("UPDATE mecanicos SET creditos = ? WHERE id = ?", (nuevos, mecanico_id))
        self.con.execute(
            "INSERT INTO movimientos_credito (mecanico_id, orden_id, puntos, motivo) VALUES (?, ?, ?, ?)",
            (mecanico_id, orden_id, nuevos - mecanico["creditos"], motivo),
        )
        return nuevos

    def ajustar_creditos(self, mecanico_id: int, puntos: int, motivo: str, orden_id: int | None) -> dict:
        """Ajuste a mano de recepción, por ejemplo por un trabajo extra o una falta."""
        if orden_id is not None:
            orden = RepositorioOrden(self.con).obtener_por_id(orden_id)
            if mecanico_id != orden["mecanico_id"] and mecanico_id not in orden["equipo"]:
                raise HTTPException(status_code=400, detail="Ese mecánico no trabajó en ese proyecto")
        referencia = f" (proyecto #{orden_id})" if orden_id else ""
        self.sumar_creditos(mecanico_id, orden_id, puntos, f"Ajuste de recepción{referencia}: {motivo}")
        return self.obtener_por_id(mecanico_id)

    def puntuaciones(self) -> list[dict]:
        """Historial general: cada vez que cambiaron los créditos de alguien, de lo más nuevo a lo más viejo."""
        filas = self.con.execute(
            """
            SELECT h.id, h.fecha, h.puntos, h.motivo, h.orden_id, h.mecanico_id, m.nombre AS mecanico,
                   v.placa, v.marca || ' ' || v.modelo AS vehiculo,
                   CASE WHEN h.motivo LIKE 'Ajuste de recepción%' THEN 'ajuste'
                        WHEN h.motivo LIKE 'Reporte de su líder%' THEN 'reporte'
                        WHEN h.motivo LIKE 'Proyecto #%' OR h.motivo LIKE 'Orden #%' THEN 'calificacion'
                        ELSE 'inicial' END AS tipo
            FROM movimientos_credito h
            JOIN mecanicos m ON m.id = h.mecanico_id
            LEFT JOIN ordenes_servicio o ON o.id = h.orden_id
            LEFT JOIN vehiculos v ON v.id = o.vehiculo_id
            ORDER BY h.fecha DESC, h.id DESC
            """
        ).fetchall()
        return [dict(fila) for fila in filas]

    def historial_creditos(self, mecanico_id: int) -> list[dict]:
        self.obtener_por_id(mecanico_id)
        filas = self.con.execute(
            """
            SELECT fecha, puntos, motivo, orden_id FROM movimientos_credito
            WHERE mecanico_id = ? ORDER BY fecha DESC, id DESC LIMIT 50
            """,
            (mecanico_id,),
        ).fetchall()
        return [dict(fila) for fila in filas]


class RepositorioRepuesto(RepositorioBase):
    tabla = "repuestos"
    columnas = ("nombre", "precio", "existencia", "costo", "tanda")
    no_encontrado = "Repuesto no encontrado"

    def hay_existencia(self, repuesto_id: int, cantidad: int) -> bool:
        return self.obtener_por_id(repuesto_id)["existencia"] >= cantidad


class RepositorioOrden(RepositorioBase):
    tabla = "ordenes_servicio"
    columnas = (
        "vehiculo_id", "mecanico_id", "fecha_ingreso", "diagnostico", "mano_obra", "indicaciones", "fecha_limite"
    )
    no_encontrado = "Orden no encontrada"

    # mecanico_id es el líder del trabajo; los demás miembros del equipo están en equipo_orden

    def obtener_por_id(self, orden_id: int) -> dict:
        orden = super().obtener_por_id(orden_id)
        orden["equipo"] = [
            fila["mecanico_id"]
            for fila in self.con.execute(
                "SELECT mecanico_id FROM equipo_orden WHERE orden_id = ? ORDER BY id", (orden_id,)
            )
        ]
        return orden

    def obtener_todos(self, **filtros) -> list[dict]:
        ordenes = super().obtener_todos(**filtros)
        equipos: dict[int, list[int]] = {}
        for fila in self.con.execute("SELECT orden_id, mecanico_id FROM equipo_orden ORDER BY id"):
            equipos.setdefault(fila["orden_id"], []).append(fila["mecanico_id"])
        for orden in ordenes:
            orden["equipo"] = equipos.get(orden["id"], [])
        return ordenes

    def crear(self, datos: dict) -> dict:
        self._validar_referencias(datos)
        miembros = self._validar_equipo(datos)
        self._validar_disponibles([datos["mecanico_id"], *miembros])
        orden = super().crear(datos)
        self._guardar_equipo(orden["id"], miembros)
        self._avisar_equipo(orden["id"], miembros)
        return self.obtener_por_id(orden["id"])

    def actualizar(self, orden_id: int, datos: dict) -> dict:
        actual = self.verificar_editable(orden_id)
        self._validar_referencias(datos, actual)
        miembros = self._validar_equipo(datos)
        # Solo se revisa a los que entran nuevos: los que ya estaban en este proyecto siguen
        ya_estaban = {actual["mecanico_id"], *actual["equipo"]}
        self._validar_disponibles([m for m in [datos["mecanico_id"], *miembros] if m not in ya_estaban])
        super().actualizar(orden_id, datos)
        self._guardar_equipo(orden_id, miembros)
        # Se avisa a los que entran; si cambió el líder, a todo el equipo
        cambio_lider = datos["mecanico_id"] != actual["mecanico_id"]
        self._avisar_equipo(orden_id, [m for m in miembros if cambio_lider or m not in actual["equipo"]])
        return self.obtener_por_id(orden_id)

    def _avisar_equipo(self, orden_id: int, miembros: list[int]) -> None:
        """Cada acompañante recibe un mensaje: con qué líder le tocó y que se dirija con él."""
        if not miembros:
            return
        fila = self.con.execute(
            """
            SELECT l.nombre AS lider, v.placa, v.marca, v.modelo, v.anio FROM ordenes_servicio o
            JOIN mecanicos l ON l.id = o.mecanico_id JOIN vehiculos v ON v.id = o.vehiculo_id WHERE o.id = ?
            """,
            (orden_id,),
        ).fetchone()
        auto = f"{fila['placa']} · {fila['marca']} {fila['modelo']} {fila['anio']}"
        RepositorioMensaje(self.con).enviar(
            miembros,
            {
                "asunto": f"Le tocó con {fila['lider']} en el proyecto #{orden_id}",
                "texto": f"Va a trabajar en el proyecto #{orden_id} ({auto}) en el equipo de {fila['lider']}, "
                f"que es el líder. Diríjase con {fila['lider']}: le dirá cuál es su tarea.",
                "orden_id": orden_id,
            },
            "Recepción",
        )

    def ocupados(self) -> dict[int, int]:
        """Mecánicos que ya trabajan en un proyecto activo: {mecanico_id: orden_id}."""
        filas = self.con.execute(
            """
            SELECT o.mecanico_id, o.id AS orden_id FROM ordenes_servicio o
            WHERE o.estado IN ('recibido', 'en reparacion')
            UNION ALL
            SELECT e.mecanico_id, e.orden_id FROM equipo_orden e
            JOIN ordenes_servicio o ON o.id = e.orden_id WHERE o.estado IN ('recibido', 'en reparacion')
            ORDER BY orden_id
            """
        ).fetchall()
        ocupados: dict[int, int] = {}
        for fila in filas:
            ocupados.setdefault(fila["mecanico_id"], fila["orden_id"])
        return ocupados

    def _validar_disponibles(self, mecanicos: list[int]) -> None:
        """Un mecánico que ya trabaja en un proyecto activo no está disponible para otro."""
        ocupados = self.ocupados()
        for mecanico_id in mecanicos:
            if mecanico_id in ocupados:
                nombre = RepositorioMecanico(self.con).obtener_por_id(mecanico_id)["nombre"]
                raise HTTPException(
                    status_code=400,
                    detail=f"{nombre} no está disponible: trabaja en el proyecto #{ocupados[mecanico_id]}",
                )

    def equipo_detallado(self, orden_id: int) -> list[dict]:
        """El líder y los acompañantes, con la tarea y la calificación que el líder dio a cada uno."""
        self.obtener_por_id(orden_id)
        filas = self.con.execute(
            """
            SELECT m.id AS mecanico_id, m.nombre, m.especialidad, m.creditos,
                   1 AS es_lider, NULL AS tarea, NULL AS calificacion
            FROM ordenes_servicio o JOIN mecanicos m ON m.id = o.mecanico_id WHERE o.id = :orden
            UNION ALL
            SELECT m.id, m.nombre, m.especialidad, m.creditos, 0, e.tarea, e.calificacion
            FROM equipo_orden e JOIN mecanicos m ON m.id = e.mecanico_id WHERE e.orden_id = :orden
            ORDER BY es_lider DESC, nombre
            """,
            {"orden": orden_id},
        ).fetchall()
        return [
            {**dict(fila), "es_lider": bool(fila["es_lider"]), "nivel": nivel_de(fila["creditos"])["nombre"]}
            for fila in filas
        ]

    def _validar_equipo(self, datos: dict) -> list[int]:
        """Los miembros deben existir, estar activos y no repetir al líder."""
        miembros = list(dict.fromkeys(datos.get("equipo") or []))
        if datos["mecanico_id"] in miembros:
            raise HTTPException(status_code=400, detail="El líder ya dirige el trabajo: no lo agregue al equipo")
        for mecanico_id in miembros:
            mecanico = RepositorioMecanico(self.con).obtener_por_id(mecanico_id)
            if not mecanico["activo"]:
                raise HTTPException(status_code=400, detail=f"{mecanico['nombre']} no está activo")
        return miembros

    def _guardar_equipo(self, orden_id: int, miembros: list[int]) -> None:
        """Deja exactamente esos miembros. Los que siguen conservan su tarea y su calificación."""
        marcadores = ", ".join("?" for _ in miembros)
        self.con.execute(
            "DELETE FROM equipo_orden WHERE orden_id = ?"
            + (f" AND mecanico_id NOT IN ({marcadores})" if miembros else ""),
            (orden_id, *miembros),
        )
        for mecanico_id in miembros:
            self.con.execute(
                "INSERT OR IGNORE INTO equipo_orden (orden_id, mecanico_id) VALUES (?, ?)",
                (orden_id, mecanico_id),
            )

    def eliminar(self, orden_id: int) -> None:
        """Borra la orden y devuelve sus repuestos al inventario."""
        self.verificar_editable(orden_id)
        detalle = RepositorioDetalle(self.con)
        for linea in detalle.obtener_de_orden(orden_id):
            detalle.quitar(orden_id, linea["id"])
        super().eliminar(orden_id)

    def verificar_editable(self, orden_id: int) -> dict:
        """Solo se pueden cambiar las órdenes que todavía están en el taller."""
        orden = self.obtener_por_id(orden_id)
        if orden["estado"] not in ESTADOS_EDITABLES:
            raise HTTPException(
                status_code=400,
                detail=f"La orden está '{orden['estado']}' y ya no se puede modificar",
            )
        return orden

    def calcular_total(self, orden_id: int) -> dict:
        orden = self.obtener_por_id(orden_id)
        repuestos = self.con.execute(
            """
            SELECT COALESCE(SUM(d.cantidad * r.precio), 0)
            FROM detalle_orden d JOIN repuestos r ON r.id = d.repuesto_id
            WHERE d.orden_id = ?
            """,
            (orden_id,),
        ).fetchone()[0]
        return {
            "orden_id": orden_id,
            "mano_obra": orden["mano_obra"],
            "repuestos": round(repuestos, 2),
            "total": round(orden["mano_obra"] + repuestos, 2),
        }

    def avanzar_estado(self, orden_id: int, calificacion: str | None = None) -> dict:
        """Pasa la orden al siguiente estado: recibido → en reparacion → listo → entregado.

        Entregar no depende de calificar: se puede calificar antes, al entregar o después.
        """
        orden = self.obtener_por_id(orden_id)
        posicion = ESTADOS_ORDEN.index(orden["estado"])
        if posicion == len(ESTADOS_ORDEN) - 1:
            raise HTTPException(status_code=400, detail="La orden ya fue entregada")
        siguiente = ESTADOS_ORDEN[posicion + 1]
        # El vehículo no sale con saldo pendiente: se cobra al entregar (ver RepositorioPago.entregar)
        if siguiente == "entregado":
            saldo = RepositorioPago(self.con).cobro(orden_id)["saldo"]
            if saldo > 0:
                raise HTTPException(status_code=400, detail=f"Falta cobrar L {saldo:,.2f}: el saldo se cobra al entregar")
        if siguiente == "entregado" and calificacion is not None:
            self.calificar(orden_id, calificacion)
        self.con.execute("UPDATE ordenes_servicio SET estado = ? WHERE id = ?", (siguiente, orden_id))
        return self.obtener_por_id(orden_id)

    def calificar(self, orden_id: int, calificacion: str) -> dict:
        """Recepción califica una sola vez el trabajo terminado; eso suma o resta créditos al equipo."""
        orden = self.obtener_por_id(orden_id)
        if orden["estado"] not in ("listo", "entregado"):
            raise HTTPException(status_code=400, detail="Solo se califica un trabajo listo o entregado")
        if orden["calificacion"] is not None:
            raise HTTPException(status_code=409, detail="Este trabajo ya fue calificado")
        self._calificar(orden, calificacion)
        return self.obtener_por_id(orden_id)

    def _calificar(self, orden: dict, calificacion: str) -> None:
        """El líder recibe los créditos de la calificación de recepción; cada miembro, la mitad
        según recepción y la mitad según la calificación que le dio su líder."""
        categoria = RepositorioVehiculo(self.con).obtener_por_id(orden["vehiculo_id"])["categoria"]
        auto = f"auto {NOMBRE_CATEGORIA[categoria].lower()}"
        self.con.execute(
            "UPDATE ordenes_servicio SET calificacion = ? WHERE id = ?", (calificacion, orden["id"])
        )
        mecanicos = RepositorioMecanico(self.con)
        mecanicos.sumar_creditos(
            orden["mecanico_id"],
            orden["id"],
            puntos_por(calificacion, categoria),
            f"Proyecto #{orden['id']} como líder: recepción «{NOMBRE_CALIFICACION[calificacion]}» ({auto})",
        )
        miembros = self.con.execute(
            "SELECT mecanico_id, calificacion FROM equipo_orden WHERE orden_id = ?", (orden["id"],)
        ).fetchall()
        for miembro in miembros:
            del_lider = NOMBRE_CALIFICACION.get(miembro["calificacion"], "sin calificar")
            mecanicos.sumar_creditos(
                miembro["mecanico_id"],
                orden["id"],
                puntos_de_miembro(calificacion, miembro["calificacion"], categoria),
                f"Proyecto #{orden['id']} en equipo: recepción «{NOMBRE_CALIFICACION[calificacion]}», "
                f"líder «{del_lider}» ({auto})",
            )

    def _validar_referencias(self, datos: dict, actual: dict | None = None) -> None:
        vehiculo = RepositorioVehiculo(self.con).obtener_por_id(datos["vehiculo_id"])
        mecanico = RepositorioMecanico(self.con).obtener_por_id(datos["mecanico_id"])
        if not mecanico["activo"]:
            raise HTTPException(status_code=400, detail="El mecánico no está activo")
        if mecanico["solo_ayudante"] and (actual is None or actual["mecanico_id"] != datos["mecanico_id"]):
            raise HTTPException(
                status_code=400,
                detail=f"{mecanico['nombre']} es solo ayudante: puede ir en el equipo, pero no como líder",
            )
        # El nivel solo se revisa al asignar: si luego baja de nivel, conserva lo que ya tenía
        sin_cambios = actual is not None and (actual["vehiculo_id"], actual["mecanico_id"]) == (
            datos["vehiculo_id"],
            datos["mecanico_id"],
        )
        if not sin_cambios and not puede_trabajar(mecanico["creditos"], vehiculo["categoria"]):
            nivel = nivel_de(mecanico["creditos"])["nombre"]
            raise HTTPException(
                status_code=400,
                detail=f"{mecanico['nombre']} es {nivel} y todavía no puede trabajar autos "
                f"{NOMBRE_CATEGORIA[vehiculo['categoria']]}",
            )


class RepositorioDetalle(RepositorioBase):
    tabla = "detalle_orden"
    columnas = ("orden_id", "repuesto_id", "cantidad")
    no_encontrado = "Ese repuesto no está en la orden"

    CONSULTA_COMPLETA = """
        SELECT d.id, d.orden_id, d.repuesto_id, r.nombre AS repuesto, d.cantidad, r.precio,
               ROUND(d.cantidad * r.precio, 2) AS subtotal
        FROM detalle_orden d JOIN repuestos r ON r.id = d.repuesto_id
    """

    def obtener_de_orden(self, orden_id: int) -> list[dict]:
        RepositorioOrden(self.con).obtener_por_id(orden_id)
        filas = self.con.execute(
            self.CONSULTA_COMPLETA + " WHERE d.orden_id = ? ORDER BY d.id", (orden_id,)
        ).fetchall()
        return [dict(fila) for fila in filas]

    def agregar(self, orden_id: int, repuesto_id: int, cantidad: int, usuario: str | None = None) -> dict:
        """Agrega el repuesto a la orden y lo descuenta del inventario."""
        RepositorioOrden(self.con).verificar_editable(orden_id)
        repuesto = RepositorioRepuesto(self.con).obtener_por_id(repuesto_id)
        if repuesto["existencia"] < cantidad:
            raise HTTPException(status_code=400, detail="No hay existencia suficiente")
        RepositorioMovimiento(self.con).registrar(
            "repuesto_usado",
            f"{repuesto['nombre']} × {cantidad} en el proyecto #{orden_id}",
            cantidad=cantidad, repuesto_id=repuesto_id, orden_id=orden_id, usuario=usuario,
        )
        self.con.execute(
            "UPDATE repuestos SET existencia = existencia - ? WHERE id = ?",
            (cantidad, repuesto_id),
        )
        # Si el repuesto ya estaba en la orden se suma la cantidad en vez de repetir la línea
        existente = self.con.execute(
            "SELECT id FROM detalle_orden WHERE orden_id = ? AND repuesto_id = ?",
            (orden_id, repuesto_id),
        ).fetchone()
        if existente:
            detalle_id = existente["id"]
            self.con.execute(
                "UPDATE detalle_orden SET cantidad = cantidad + ? WHERE id = ?",
                (cantidad, detalle_id),
            )
        else:
            detalle_id = super().crear(
                {"orden_id": orden_id, "repuesto_id": repuesto_id, "cantidad": cantidad}
            )["id"]
        return dict(
            self.con.execute(self.CONSULTA_COMPLETA + " WHERE d.id = ?", (detalle_id,)).fetchone()
        )

    def quitar(self, orden_id: int, detalle_id: int, usuario: str | None = None) -> None:
        """Quita la línea de la orden y devuelve los repuestos al inventario."""
        RepositorioOrden(self.con).verificar_editable(orden_id)
        detalle = self.obtener_por_id(detalle_id)
        if detalle["orden_id"] != orden_id:
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        self.con.execute(
            "UPDATE repuestos SET existencia = existencia + ? WHERE id = ?",
            (detalle["cantidad"], detalle["repuesto_id"]),
        )
        nombre = RepositorioRepuesto(self.con).obtener_por_id(detalle["repuesto_id"])["nombre"]
        RepositorioMovimiento(self.con).registrar(
            "repuesto_devuelto",
            f"{nombre} × {detalle['cantidad']} devuelto al almacén desde el proyecto #{orden_id}",
            cantidad=detalle["cantidad"], repuesto_id=detalle["repuesto_id"], orden_id=orden_id, usuario=usuario,
        )
        super().eliminar(detalle_id)


class RepositorioUsuario(RepositorioBase):
    """Cuentas de acceso. Se crean con seguridad.registrar_usuario para encriptar la contraseña."""

    tabla = "usuarios"
    no_encontrado = "Cuenta no encontrada"

    def listar(self) -> list[dict]:
        filas = self.con.execute(
            """
            SELECT u.id, u.username, u.rol, u.nombre, u.mecanico_id, m.nombre AS mecanico,
                   u.correo, m.correo AS correo_ficha
            FROM usuarios u LEFT JOIN mecanicos m ON m.id = u.mecanico_id
            ORDER BY u.rol, u.username
            """
        ).fetchall()
        return [dict(fila) for fila in filas]

    def cambiar_correo(self, usuario_id: int, correo: str | None) -> None:
        self.obtener_por_id(usuario_id)
        self.con.execute("UPDATE usuarios SET correo = ? WHERE id = ?", (correo, usuario_id))


class RepositorioNotificacion(RepositorioBase):
    """Avisos de los mecánicos para recepción."""

    tabla = "notificaciones"
    columnas = ("tipo", "mensaje", "orden_id", "mecanico_id")
    no_encontrado = "Notificación no encontrada"

    def listar(self, solo_no_leidas: bool = False) -> list[dict]:
        where = " WHERE n.leida = 0" if solo_no_leidas else ""
        filas = self.con.execute(
            "SELECT n.*, m.nombre AS mecanico FROM notificaciones n "
            "LEFT JOIN mecanicos m ON m.id = n.mecanico_id" + where + " ORDER BY n.id DESC"
        ).fetchall()
        return [dict(fila) for fila in filas]

    def marcar_leida(self, notificacion_id: int) -> None:
        self.obtener_por_id(notificacion_id)
        self.con.execute("UPDATE notificaciones SET leida = 1 WHERE id = ?", (notificacion_id,))

    def marcar_todas(self) -> int:
        return self.con.execute("UPDATE notificaciones SET leida = 1 WHERE leida = 0").rowcount

    def de_orden(self, orden_id: int) -> list[dict]:
        """Avisos de un proyecto en orden de llegada: los problemas que surgieron y la nota final."""
        filas = self.con.execute(
            """
            SELECT n.tipo, n.mensaje, n.fecha, m.nombre AS mecanico FROM notificaciones n
            LEFT JOIN mecanicos m ON m.id = n.mecanico_id
            WHERE n.orden_id = ? AND n.tipo IN ('avance', 'listo') ORDER BY n.id
            """,
            (orden_id,),
        ).fetchall()
        return [dict(fila) for fila in filas]


class RepositorioReporte(RepositorioBase):
    """Informes de los mecánicos sobre el equipo, los repuestos o la seguridad del taller."""

    tabla = "reportes"
    columnas = ("mecanico_id", "orden_id", "tipo", "titulo", "descripcion", "sobre_mecanico_id")
    no_encontrado = "Reporte no encontrado"

    # Sin la columna pdf (que pesa): solo se dice si la copia existe
    CONSULTA_COMPLETA = (
        "SELECT r.id, r.mecanico_id, r.orden_id, r.tipo, r.titulo, r.descripcion, r.estado, r.fecha, "
        "r.sobre_mecanico_id, r.penalizacion, r.comentario, r.pdf IS NOT NULL AS tiene_pdf, "
        "m.nombre AS mecanico, s.nombre AS sobre_mecanico FROM reportes r "
        "JOIN mecanicos m ON m.id = r.mecanico_id LEFT JOIN mecanicos s ON s.id = r.sobre_mecanico_id"
    )

    def listar(
        self,
        mecanico_id: int | None = None,
        estado: str | None = None,
        orden_id: int | None = None,
        tipo: str | None = None,
    ) -> list[dict]:
        filtros = {"r.mecanico_id": mecanico_id, "r.estado": estado, "r.orden_id": orden_id, "r.tipo": tipo}
        filtros = {campo: valor for campo, valor in filtros.items() if valor is not None}
        where = " AND ".join(f"{campo} = ?" for campo in filtros)
        filas = self.con.execute(
            self.CONSULTA_COMPLETA + (f" WHERE {where}" if where else "") + " ORDER BY r.id DESC",
            list(filtros.values()),
        ).fetchall()
        return [dict(fila) for fila in filas]

    def obtener_completo(self, reporte_id: int) -> dict:
        self.obtener_por_id(reporte_id)
        return dict(
            self.con.execute(self.CONSULTA_COMPLETA + " WHERE r.id = ?", (reporte_id,)).fetchone()
        )

    def guardar_pdf(self, reporte_id: int) -> None:
        """Guarda junto al reporte una copia en PDF con la información con la que se envió."""
        reporte = self.obtener_completo(reporte_id)
        if reporte["orden_id"] is not None:
            fila = self.con.execute(
                "SELECT v.placa FROM ordenes_servicio o JOIN vehiculos v ON v.id = o.vehiculo_id WHERE o.id = ?",
                (reporte["orden_id"],),
            ).fetchone()
            reporte["placa"] = fila["placa"] if fila else None
        self.con.execute("UPDATE reportes SET pdf = ? WHERE id = ?", (reporte_pdf(reporte), reporte_id))

    def pdf(self, reporte_id: int, mecanico_id: int | None = None) -> bytes:
        """La copia en PDF. Un mecánico solo puede bajar las de sus propios reportes."""
        reporte = self.obtener_por_id(reporte_id)
        if mecanico_id is not None and reporte["mecanico_id"] != mecanico_id:
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        if reporte["pdf"] is None:
            self.guardar_pdf(reporte_id)
            reporte = self.obtener_por_id(reporte_id)
        return reporte["pdf"]

    def crear_de_mecanico(self, mecanico_id: int, datos: dict) -> dict:
        """Guarda el reporte y avisa a recepción. Solo puede mencionar órdenes del mismo mecánico."""
        if datos.get("orden_id") is not None:
            RepositorioTrabajos(self.con, mecanico_id).obtener(datos["orden_id"])
        reporte = self.crear({**datos, "mecanico_id": mecanico_id})
        mecanico = RepositorioMecanico(self.con).obtener_por_id(mecanico_id)
        RepositorioNotificacion(self.con).crear(
            {
                "tipo": "reporte",
                "mensaje": f"Nuevo reporte de {mecanico['nombre']}: {datos['titulo']}",
                "orden_id": datos.get("orden_id"),
                "mecanico_id": mecanico_id,
            }
        )
        self.guardar_pdf(reporte["id"])
        return self.obtener_completo(reporte["id"])

    def resolver(self, reporte_id: int, penalizacion: int = 0, comentario: str | None = None) -> dict:
        """Cierra el reporte. Si es de un líder sobre su equipo, recepción puede bajarle créditos
        al reportado, y el reportado recibe el reporte en su bandeja."""
        reporte = self.obtener_completo(reporte_id)
        if reporte["estado"] == "resuelto":
            raise HTTPException(status_code=400, detail="Este reporte ya fue resuelto")
        sobre = reporte["sobre_mecanico_id"]
        if penalizacion and sobre is None:
            raise HTTPException(status_code=400, detail="Este reporte no es sobre un mecánico: no se puede penalizar")
        if sobre is not None:
            if penalizacion:
                RepositorioMecanico(self.con).sumar_creditos(
                    sobre, reporte["orden_id"], -penalizacion, f"Reporte de su líder: «{reporte['titulo']}»"
                )
            texto = f"{reporte['mecanico']} lo reportó: {reporte['descripcion']}"
            texto += f"\n\nRecepción le bajó {penalizacion} créditos." if penalizacion else "\n\nRecepción no le bajó créditos."
            if comentario:
                texto += f"\nComentario de recepción: {comentario}"
            RepositorioMensaje(self.con).crear(
                {
                    "mecanico_id": sobre,
                    "remitente": "Recepción",
                    "asunto": f"Reporte de su líder: {reporte['titulo']}",
                    "texto": texto,
                    "orden_id": reporte["orden_id"],
                }
            )
        self.con.execute(
            "UPDATE reportes SET estado = 'resuelto', penalizacion = ?, comentario = ? WHERE id = ?",
            (penalizacion if sobre is not None else None, comentario, reporte_id),
        )
        return self.obtener_completo(reporte_id)


class RepositorioTrabajos:
    """Las órdenes de un mecánico vistas desde su área: las que dirige como líder y las que
    acompaña como miembro del equipo. Solo ve y cambia esas."""

    # :m es el mecánico que consulta
    PARTICIPA = """(o.mecanico_id = :m OR EXISTS (
        SELECT 1 FROM equipo_orden e WHERE e.orden_id = o.id AND e.mecanico_id = :m))"""
    CONSULTA = f"""
        SELECT o.id, o.estado, o.fecha_ingreso, o.diagnostico, o.calificacion, o.indicaciones, o.fecha_limite,
               v.placa, v.marca, v.modelo, v.anio, v.categoria, v.transmision, c.nombre AS cliente,
               l.nombre AS lider, o.mecanico_id = :m AS soy_lider
        FROM ordenes_servicio o
        JOIN vehiculos v ON v.id = o.vehiculo_id
        JOIN clientes c ON c.id = v.cliente_id
        JOIN mecanicos l ON l.id = o.mecanico_id
        WHERE {PARTICIPA}
    """
    NOMBRE_ESTADO = {"recibido": "por empezar", "en reparacion": "en reparación"}

    def __init__(self, con: sqlite3.Connection, mecanico_id: int):
        self.con = con
        self.mecanico_id = mecanico_id

    def listar(self) -> list[dict]:
        filas = self.con.execute(
            self.CONSULTA + " ORDER BY o.fecha_ingreso DESC, o.id DESC", {"m": self.mecanico_id}
        ).fetchall()
        return [self._con_booleanos(fila) for fila in filas]

    def obtener(self, orden_id: int) -> dict:
        # Una orden en la que no participa responde igual que una que no existe
        fila = self.con.execute(
            self.CONSULTA + " AND o.id = :orden", {"m": self.mecanico_id, "orden": orden_id}
        ).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail="Orden no encontrada")
        return self._con_booleanos(fila)

    def detalle(self, orden_id: int) -> dict:
        trabajo = self.obtener(orden_id)
        repuestos = self.con.execute(
            """
            SELECT r.nombre AS repuesto, d.cantidad
            FROM detalle_orden d JOIN repuestos r ON r.id = d.repuesto_id
            WHERE d.orden_id = ? ORDER BY d.id
            """,
            (orden_id,),
        ).fetchall()
        creditos = self.con.execute(
            "SELECT SUM(puntos) FROM movimientos_credito WHERE orden_id = ? AND mecanico_id = ?",
            (orden_id, self.mecanico_id),
        ).fetchone()[0]
        # Los reportes del líder sobre su equipo solo los ve el líder (y recepción)
        reportes = (
            RepositorioReporte(self.con).listar(orden_id=orden_id, tipo="desempeno")
            if trabajo["soy_lider"]
            else []
        )
        return {
            **trabajo,
            "repuestos": [dict(fila) for fila in repuestos],
            "creditos": creditos,
            "equipo": RepositorioOrden(self.con).equipo_detallado(orden_id),
            "novedades": RepositorioNotificacion(self.con).de_orden(orden_id),
            "puedo_dirigir": self._puede_dirigir(trabajo),
            "reportes_equipo": reportes,
            "peticiones": RepositorioPeticion(self.con).listar(orden_id=orden_id),
        }

    def pedir_material(self, orden_id: int, datos: dict) -> dict:
        """Cualquiera del equipo puede pedir material al almacén mientras dura el trabajo."""
        trabajo = self.obtener(orden_id)
        if trabajo["estado"] not in ESTADOS_EDITABLES:
            raise HTTPException(status_code=400, detail="Este trabajo ya terminó")
        RepositorioRepuesto(self.con).obtener_por_id(datos["repuesto_id"])
        peticiones = RepositorioPeticion(self.con)
        peticion = peticiones.crear({**datos, "orden_id": orden_id, "mecanico_id": self.mecanico_id})
        return peticiones.obtener_completa(peticion["id"])

    def iniciar(self, orden_id: int) -> dict:
        trabajo = self._exigir_lider(orden_id)
        if trabajo["estado"] != "recibido":
            raise HTTPException(status_code=400, detail="Este trabajo ya fue empezado")
        self._cambiar_estado(orden_id, "en reparacion")
        return self.detalle(orden_id)

    def marcar_listo(self, orden_id: int, nota: str | None) -> dict:
        """Termina la reparación y avisa a recepción. Con esto el líder pierde sus permisos."""
        trabajo = self._exigir_lider(orden_id)
        if trabajo["estado"] == "recibido":
            raise HTTPException(status_code=400, detail="Primero empiece la reparación")
        if trabajo["estado"] != "en reparacion":
            raise HTTPException(status_code=400, detail="Este trabajo ya fue marcado como listo")
        sin_calificar = self.con.execute(
            "SELECT COUNT(*) FROM equipo_orden WHERE orden_id = ? AND calificacion IS NULL", (orden_id,)
        ).fetchone()[0]
        if sin_calificar:
            raise HTTPException(
                status_code=400,
                detail="Califique el trabajo de cada miembro del equipo antes de marcarlo como listo",
            )
        self._cambiar_estado(orden_id, "listo")
        mensaje = (
            f"El proyecto #{orden_id} ({trabajo['placa']}, {trabajo['marca']} {trabajo['modelo']}) "
            "está listo para entregar."
        )
        self._avisar("listo", mensaje + (f" Nota: {nota}" if nota else ""), orden_id)
        return self.detalle(orden_id)

    def enviar_aviso(self, orden_id: int, mensaje: str) -> None:
        """Cuenta a recepción cómo va un trabajo que todavía no está listo."""
        trabajo = self.obtener(orden_id)
        if trabajo["estado"] not in ESTADOS_EDITABLES:
            raise HTTPException(status_code=400, detail="Este trabajo ya terminó")
        estado = self.NOMBRE_ESTADO[trabajo["estado"]]
        self._avisar("avance", f"Proyecto #{orden_id} ({trabajo['placa']}) sigue {estado}: {mensaje}", orden_id)

    # ---------- Lo que solo puede hacer el líder, y solo mientras dura el trabajo ----------
    def dirigir_miembro(self, orden_id: int, miembro_id: int, cambios: dict) -> dict:
        """Asigna la tarea de un miembro y/o califica su trabajo."""
        self._exigir_direccion(orden_id)
        self._exigir_miembro(orden_id, miembro_id)
        campos = [campo for campo in ("tarea", "calificacion") if campo in cambios]
        if campos:
            self.con.execute(
                f"UPDATE equipo_orden SET {', '.join(f'{c} = ?' for c in campos)} "
                "WHERE orden_id = ? AND mecanico_id = ?",
                (*(cambios[c] for c in campos), orden_id, miembro_id),
            )
        return self.detalle(orden_id)

    def reportar_miembro(self, orden_id: int, datos: dict) -> dict:
        """Reporte del líder sobre un miembro de su equipo; también avisa a recepción."""
        self._exigir_direccion(orden_id)
        miembro = self._exigir_miembro(orden_id, datos["sobre_mecanico_id"])
        reportes = RepositorioReporte(self.con)
        reporte = reportes.crear(
            {**datos, "mecanico_id": self.mecanico_id, "orden_id": orden_id, "tipo": "desempeno"}
        )
        lider = RepositorioMecanico(self.con).obtener_por_id(self.mecanico_id)
        self._avisar(
            "reporte",
            f"Reporte del líder {lider['nombre']} sobre {miembro['nombre']} (orden #{orden_id}): {datos['titulo']}",
            orden_id,
        )
        reportes.guardar_pdf(reporte["id"])
        return reportes.obtener_completo(reporte["id"])

    def perfil(self, usuario: str) -> dict:
        mecanico = RepositorioMecanico(self.con).obtener_por_id(self.mecanico_id)
        por_estado = dict(
            self.con.execute(
                f"SELECT estado, COUNT(*) FROM ordenes_servicio o WHERE {self.PARTICIPA} GROUP BY estado",
                {"m": self.mecanico_id},
            ).fetchall()
        )
        calificaciones = dict(
            self.con.execute(
                f"""
                SELECT calificacion, COUNT(*) FROM ordenes_servicio o
                WHERE {self.PARTICIPA} AND calificacion IS NOT NULL GROUP BY calificacion
                """,
                {"m": self.mecanico_id},
            ).fetchall()
        )
        historial = self.con.execute(
            """
            SELECT fecha, puntos, motivo, orden_id FROM movimientos_credito
            WHERE mecanico_id = ? ORDER BY fecha DESC, id DESC LIMIT 20
            """,
            (self.mecanico_id,),
        ).fetchall()
        return {
            "usuario": usuario,
            **{campo: mecanico[campo] for campo in ("nombre", "especialidad", "telefono", "correo", "fecha_contratacion", "creditos", "solo_ayudante")},
            "nivel": nivel_de(mecanico["creditos"]),
            "estadisticas": {
                "por_empezar": por_estado.get("recibido", 0),
                "en_reparacion": por_estado.get("en reparacion", 0),
                "listos": por_estado.get("listo", 0),
                "entregados": por_estado.get("entregado", 0),
                "calificaciones": {c: calificaciones.get(c, 0) for c in ("excelente", "bien", "con problemas", "rehacer")},
            },
            "historial": [dict(fila) for fila in historial],
        }

    @staticmethod
    def _con_booleanos(fila: sqlite3.Row) -> dict:
        return {**dict(fila), "soy_lider": bool(fila["soy_lider"])}

    @staticmethod
    def _puede_dirigir(trabajo: dict) -> bool:
        return trabajo["soy_lider"] and trabajo["estado"] in ESTADOS_EDITABLES

    def _exigir_lider(self, orden_id: int) -> dict:
        trabajo = self.obtener(orden_id)
        if not trabajo["soy_lider"]:
            raise HTTPException(status_code=403, detail="Solo el líder del trabajo puede hacer esto")
        return trabajo

    def _exigir_direccion(self, orden_id: int) -> dict:
        trabajo = self._exigir_lider(orden_id)
        if not self._puede_dirigir(trabajo):
            raise HTTPException(
                status_code=400, detail="El trabajo ya terminó: sus permisos de líder ya no aplican"
            )
        return trabajo

    def _exigir_miembro(self, orden_id: int, mecanico_id: int) -> dict:
        fila = self.con.execute(
            """
            SELECT m.id, m.nombre FROM equipo_orden e JOIN mecanicos m ON m.id = e.mecanico_id
            WHERE e.orden_id = ? AND e.mecanico_id = ?
            """,
            (orden_id, mecanico_id),
        ).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail="Ese mecánico no es parte del equipo")
        return dict(fila)

    def _cambiar_estado(self, orden_id: int, estado: str) -> None:
        self.con.execute("UPDATE ordenes_servicio SET estado = ? WHERE id = ?", (estado, orden_id))

    def _avisar(self, tipo: str, mensaje: str, orden_id: int) -> None:
        RepositorioNotificacion(self.con).crear(
            {"tipo": tipo, "mensaje": mensaje, "orden_id": orden_id, "mecanico_id": self.mecanico_id}
        )


class RepositorioPeticion(RepositorioBase):
    """Material que piden los mecánicos; recepción lo envía desde el almacén o lo rechaza."""

    tabla = "peticiones"
    columnas = ("orden_id", "mecanico_id", "repuesto_id", "cantidad", "motivo")
    no_encontrado = "Petición no encontrada"

    CONSULTA_COMPLETA = """
        SELECT p.*, v.placa, m.nombre AS mecanico, r.nombre AS repuesto, r.existencia,
               (SELECT t.estado FROM tareas t WHERE t.peticion_id = p.id ORDER BY t.id DESC LIMIT 1) AS estado_traslado
        FROM peticiones p
        JOIN ordenes_servicio o ON o.id = p.orden_id
        JOIN vehiculos v ON v.id = o.vehiculo_id
        JOIN mecanicos m ON m.id = p.mecanico_id
        JOIN repuestos r ON r.id = p.repuesto_id
    """

    def listar(self, estado: str | None = None, orden_id: int | None = None) -> list[dict]:
        filtros = {"p.estado": estado, "p.orden_id": orden_id}
        filtros = {campo: valor for campo, valor in filtros.items() if valor is not None}
        where = " AND ".join(f"{campo} = ?" for campo in filtros)
        filas = self.con.execute(
            self.CONSULTA_COMPLETA + (f" WHERE {where}" if where else "") + " ORDER BY p.id DESC",
            list(filtros.values()),
        ).fetchall()
        return [dict(fila) for fila in filas]

    def obtener_completa(self, peticion_id: int) -> dict:
        self.obtener_por_id(peticion_id)
        return dict(self.con.execute(self.CONSULTA_COMPLETA + " WHERE p.id = ?", (peticion_id,)).fetchone())

    def enviar(self, peticion_id: int, usuario: str | None = None) -> dict:
        """Acepta la solicitud y manda el material: se agrega al proyecto, se descuenta del almacén
        y el mecánico que lo pidió recibe un aviso en su bandeja."""
        self._exigir_pendiente(peticion_id)
        peticion = self.obtener_completa(peticion_id)
        RepositorioDetalle(self.con).agregar(
            peticion["orden_id"], peticion["repuesto_id"], peticion["cantidad"], usuario
        )
        self._responder(peticion_id, "enviada", None)
        material = f"{peticion['repuesto']} × {peticion['cantidad']}"
        RepositorioMovimiento(self.con).registrar(
            "solicitud_aceptada",
            f"Solicitud de {peticion['mecanico']}: {material} al proyecto #{peticion['orden_id']}",
            cantidad=peticion["cantidad"], repuesto_id=peticion["repuesto_id"],
            orden_id=peticion["orden_id"], usuario=usuario,
        )
        # Los auxiliares reciben la tarea de llevar la pieza al taller del mecánico que la pidió
        taller = self.con.execute(
            "SELECT t.id, t.nombre FROM mecanicos m JOIN talleres t ON t.id = m.taller_id WHERE m.id = ?",
            (peticion["mecanico_id"],),
        ).fetchone()
        destino = f"al {taller['nombre']}" if taller else f"al proyecto #{peticion['orden_id']}"
        RepositorioTarea(self.con).crear(
            {
                "tipo": "entregar_pieza",
                "titulo": f"Llevar {material} {destino}",
                "detalle": f"Entregar a {peticion['mecanico']} para el proyecto #{peticion['orden_id']} ({peticion['placa']}).",
                "taller_id": taller["id"] if taller else None,
                "orden_id": peticion["orden_id"],
                "repuesto_id": peticion["repuesto_id"],
                "cantidad": peticion["cantidad"],
                "peticion_id": peticion_id,
                "creada_por": usuario,
            }
        )
        # El mecánico recibe el aviso con el botón «Recibido»
        RepositorioMensaje(self.con).crear(
            {
                "mecanico_id": peticion["mecanico_id"],
                "remitente": "Recepción",
                "asunto": f"Producto enviado: {material}",
                "texto": (
                    f"Recepción aceptó su solicitud y envió {material} al proyecto #{peticion['orden_id']}. "
                    f"Un auxiliar se lo llevará {destino}. Cuando lo tenga, presione «Recibido»."
                ),
                "orden_id": peticion["orden_id"],
                "peticion_id": peticion_id,
            }
        )
        return self.obtener_completa(peticion_id)

    def recibir(self, peticion_id: int, mecanico_id: int) -> dict:
        """El mecánico confirma que le llegó el material; queda en el historial de entregas."""
        peticion = self.obtener_por_id(peticion_id)
        if peticion["mecanico_id"] != mecanico_id:
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        if peticion["estado"] != "enviada":
            raise HTTPException(status_code=400, detail="Esta solicitud todavía no fue enviada")
        if peticion["recibida_en"]:
            raise HTTPException(status_code=400, detail="Ya confirmó que recibió este material")
        self.con.execute(
            "UPDATE peticiones SET recibida_en = datetime('now', 'localtime') WHERE id = ?", (peticion_id,)
        )
        self.con.execute("UPDATE mensajes SET leido = 1 WHERE peticion_id = ?", (peticion_id,))
        return self.obtener_completa(peticion_id)

    def entregas(self) -> list[dict]:
        """Material enviado a los mecánicos: el traslado del auxiliar y la confirmación de recibido."""
        filas = self.con.execute(
            """
            SELECT p.id, p.orden_id, v.placa, m.nombre AS mecanico, ta.nombre AS taller, r.nombre AS repuesto,
                   p.cantidad, p.fecha, p.fecha_respuesta, p.recibida_en,
                   t.id AS tarea_id, t.estado AS estado_traslado, COALESCE(u.nombre, u.username) AS auxiliar,
                   t.realizada_en AS entregada_en
            FROM peticiones p
            JOIN ordenes_servicio o ON o.id = p.orden_id
            JOIN vehiculos v ON v.id = o.vehiculo_id
            JOIN mecanicos m ON m.id = p.mecanico_id
            JOIN repuestos r ON r.id = p.repuesto_id
            LEFT JOIN talleres ta ON ta.id = m.taller_id
            LEFT JOIN tareas t ON t.peticion_id = p.id
            LEFT JOIN usuarios u ON u.id = t.asignado_a
            WHERE p.estado = 'enviada'
            ORDER BY p.fecha_respuesta DESC, p.id DESC
            """
        ).fetchall()
        return [dict(fila) for fila in filas]

    def rechazar(self, peticion_id: int, respuesta: str) -> dict:
        self._exigir_pendiente(peticion_id)
        self._responder(peticion_id, "rechazada", respuesta)
        return self.obtener_completa(peticion_id)

    def _exigir_pendiente(self, peticion_id: int) -> dict:
        peticion = self.obtener_por_id(peticion_id)
        if peticion["estado"] != "pendiente":
            raise HTTPException(status_code=400, detail=f"Esta petición ya fue {peticion['estado']}")
        return peticion

    def _responder(self, peticion_id: int, estado: str, respuesta: str | None) -> None:
        self.con.execute(
            """
            UPDATE peticiones SET estado = ?, respuesta = ?, fecha_respuesta = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (estado, respuesta, peticion_id),
        )


class RepositorioPago(RepositorioBase):
    """Cobros a los clientes. Un proyecto se puede pagar en partes, sin pasarse del total."""

    tabla = "pagos"
    columnas = ("orden_id", "monto", "tipo", *COLUMNAS_PAGADOR, "registrado_por")
    no_encontrado = "Pago no encontrado"

    CONSULTA_COBROS = f"""
        SELECT o.id, o.estado, o.fecha_ingreso, o.fecha_limite, o.fecha_listo, v.placa, v.marca, v.modelo,
               c.nombre AS cliente, c.telefono, {TOTAL_ORDEN} AS total, {PAGADO_ORDEN} AS pagado,
               {DESCUENTO_ORDEN} AS descuento,
               (SELECT MAX(p.fecha) FROM pagos p WHERE p.orden_id = o.id) AS ultimo_pago
        FROM ordenes_servicio o
        JOIN vehiculos v ON v.id = o.vehiculo_id
        JOIN clientes c ON c.id = v.cliente_id
    """

    def cobros(self, estado_pago: str | None = None) -> list[dict]:
        filas = self.con.execute(self.CONSULTA_COBROS + " ORDER BY o.id DESC").fetchall()
        cobros = [self._con_saldo(fila) for fila in filas]
        return [c for c in cobros if estado_pago is None or c["estado_pago"] == estado_pago]

    def cobro(self, orden_id: int) -> dict:
        RepositorioOrden(self.con).obtener_por_id(orden_id)
        fila = self.con.execute(self.CONSULTA_COBROS + " WHERE o.id = ?", (orden_id,)).fetchone()
        pagos = self.con.execute(
            f"SELECT {', '.join('p.' + c for c in COLUMNAS_PAGO)}, {FACTURA_DE_PAGO} FROM pagos p "
            "WHERE p.orden_id = ? ORDER BY p.fecha, p.id",
            (orden_id,),
        ).fetchall()
        return {**self._con_saldo(fila), "pagos": [dict(pago) for pago in pagos]}

    def anticipos(self) -> list[dict]:
        """Todos los anticipos, del más reciente al más viejo, con el proyecto al que se abonaron."""
        filas = self.con.execute(
            f"""
            SELECT {', '.join('p.' + c for c in COLUMNAS_PAGO)}, {FACTURA_DE_PAGO}, o.estado, o.fecha_limite, v.placa, v.marca, v.modelo,
                   v.categoria, c.nombre AS cliente
            FROM pagos p
            JOIN ordenes_servicio o ON o.id = p.orden_id
            JOIN vehiculos v ON v.id = o.vehiculo_id
            JOIN clientes c ON c.id = v.cliente_id
            WHERE p.tipo = 'anticipo'
            ORDER BY p.fecha DESC, p.id DESC
            """
        ).fetchall()
        return [dict(fila) for fila in filas]

    def registrar(self, orden_id: int, datos: dict, usuario: str) -> dict:
        """Registra un pago o un anticipo: el anticipo antes de que el trabajo esté listo y el pago, después."""
        RepositorioCaja(self.con).exigir_abierta()
        cobro = self.cobro(orden_id)
        if cobro["saldo"] <= 0:
            raise HTTPException(status_code=400, detail="Este proyecto ya está pagado")
        if datos["tipo"] == "anticipo" and cobro["estado"] not in ESTADOS_EDITABLES:
            raise HTTPException(
                status_code=400,
                detail="Los anticipos se registran antes de que el trabajo esté listo; registre un pago",
            )
        # El trabajo se cobra cuando ya está listo; antes solo se aceptan anticipos
        if datos["tipo"] == "pago" and cobro["estado"] in ESTADOS_EDITABLES:
            raise HTTPException(
                status_code=400,
                detail="El trabajo todavía no está listo para cobrarse; registre un pago anticipado",
            )
        # Código de descuento: se canjea aquí (una sola vez) y baja el saldo del proyecto
        codigo, descuento = None, 0.0
        if datos.get("codigo_descuento"):
            if cobro["descuento"] > 0:
                raise HTTPException(status_code=400, detail="Este proyecto ya tiene un código de descuento aplicado")
            codigo, descuento = RepositorioDescuento(self.con).canjear(
                datos["codigo_descuento"], base=cobro["total"], tope=cobro["saldo"], usuario=usuario, orden_id=orden_id
            )
            cobro = self.cobro(orden_id)
            if cobro["saldo"] <= 0:
                raise HTTPException(status_code=400, detail="El descuento cubre todo el saldo: no queda nada que cobrar con factura")
        if round(datos["monto"], 2) > cobro["saldo"]:
            con_codigo = f" después del descuento de L {descuento:,.2f}" if descuento else ""
            raise HTTPException(status_code=400, detail=f"El pago es mayor que el saldo{con_codigo} (L {cobro['saldo']:,.2f})")
        monto = round(datos["monto"], 2)
        pago = self.crear({**datos, "monto": monto, "orden_id": orden_id, "registrado_por": usuario})
        nombre = "Anticipo" if datos["tipo"] == "anticipo" else "Pago"
        # Factura del SAR: número correlativo del talonario vigente e ISV desglosado
        factura = RepositorioFacturacion(self.con).emitir(
            cliente_nombre=nombre_pagador(datos), cliente_rtn=datos.get("cliente_rtn"),
            descripcion=f"{nombre} del servicio de taller · proyecto #{orden_id} · {cobro['placa']} {cobro['marca']} {cobro['modelo']}",
            subtotal=monto + descuento, descuento=descuento, codigo=codigo["codigo"] if codigo else None,
            pago_id=pago["id"], orden_id=orden_id, fecha=pago["fecha"],
        )
        if codigo:
            RepositorioDescuento(self.con).anotar_factura(codigo["id"], factura["numero"], pago_id=pago["id"])
        RepositorioMovimiento(self.con).registrar(
            datos["tipo"],
            f"{nombre} del proyecto #{orden_id} · {datos['pagador_nombres']} {datos['pagador_apellidos']} "
            f"· {datos['metodo']} · factura {factura['numero']}"
            + (f" · código {codigo['codigo']}: L {descuento:,.2f} de descuento" if codigo else ""),
            monto=monto, orden_id=orden_id, usuario=usuario, pago_id=pago["id"],
        )
        # La factura en PDF se guarda junto al pago
        self.guardar_factura(pago["id"])
        return self.cobro(orden_id)

    def entregar(self, orden_id: int, pago: dict | None, usuario: str) -> dict:
        """Entrega el vehículo. Ya pagado: solo se entrega. Con abonos o sin pagos: se cobra todo lo que falta."""
        cobro = self.cobro(orden_id)
        if cobro["estado"] != "listo":
            raise HTTPException(status_code=400, detail="Solo se entrega un trabajo que está listo")
        if cobro["saldo"] > 0:
            if pago is None:
                raise HTTPException(status_code=400, detail=f"Falta cobrar L {cobro['saldo']:,.2f}: el saldo se cobra al entregar")
            if not pago.get("codigo_descuento") and round(pago["monto"], 2) != cobro["saldo"]:
                raise HTTPException(status_code=400, detail=f"Al entregar se cobra todo el saldo: L {cobro['saldo']:,.2f}")
            self.registrar(orden_id, {**pago, "tipo": "pago"}, usuario)
            falta = self.cobro(orden_id)["saldo"]
            if falta > 0:  # con un código, el monto debe ser el saldo que quedó después del descuento
                raise HTTPException(status_code=400, detail=f"Al entregar se cobra todo el saldo: faltarían L {falta:,.2f}")
        elif pago is not None:
            raise HTTPException(status_code=400, detail="Este proyecto ya está pagado: solo se entrega")
        RepositorioOrden(self.con).avanzar_estado(orden_id)
        return self.cobro(orden_id)

    def guardar_factura(self, pago_id: int) -> None:
        pago = self.obtener_por_id(pago_id)
        factura = RepositorioFacturacion(self.con).de_pago(pago_id)
        if factura is not None:
            cobro = self.con.execute(self.CONSULTA_COBROS + " WHERE o.id = ?", (pago["orden_id"],)).fetchone()
            pagado = self.con.execute(
                "SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE orden_id = ? AND id <= ?", (pago["orden_id"], pago_id)
            ).fetchone()[0]
            contenido = pdf_factura_sar(factura, pago, [
                ("Proyecto", f"#{cobro['id']} · {cobro['placa']} · {cobro['marca']} {cobro['modelo']}"),
                ("Cliente del taller", cobro["cliente"]),
                ("Total del proyecto", dinero(cobro["total"])),
                ("Pagado hasta este cobro", dinero(pagado)),
                ("Saldo pendiente", dinero(max(0, round(cobro["total"] - pagado, 2)))),
            ])
            self.con.execute("UPDATE pagos SET factura = ? WHERE id = ?", (contenido, pago_id))
            return
        proyecto = self.con.execute(
            self.CONSULTA_COBROS + " WHERE o.id = ?", (pago["orden_id"],)
        ).fetchone()
        # Lo pagado hasta este cobro (incluido), para que el saldo no cambie con pagos posteriores
        pagado = self.con.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE orden_id = ? AND id <= ?", (pago["orden_id"], pago_id)
        ).fetchone()[0]
        es_anticipo = pago["tipo"] == "anticipo"
        contenido = comprobante_pdf({
            "tipo": pago["tipo"],
            "numero": f"P-{pago_id:06d}",
            "fecha": pago["fecha"],
            "monto": pago["monto"],
            "pagador": nombre_pagador(pago),
            "identidad": pago["pagador_identidad"],
            "correo": pago["pagador_correo"],
            "concepto": [
                ("Proyecto", f"#{proyecto['id']} · {proyecto['placa']} · {proyecto['marca']} {proyecto['modelo']}"),
                ("Cliente", proyecto["cliente"]),
                ("Tipo de cobro", "Pago anticipado (antes de que el trabajo esté listo)" if es_anticipo else "Pago del trabajo de taller"),
            ],
            "detalle": [
                *([d["repuesto"], str(d["cantidad"]), dinero(d["precio"]), dinero(d["subtotal"])]
                  for d in RepositorioDetalle(self.con).obtener_de_orden(pago["orden_id"])),
                ["Mano de obra", "—", "—", dinero(RepositorioOrden(self.con).obtener_por_id(pago["orden_id"])["mano_obra"])],
            ],
            "forma": forma_de_pago(pago),
            "totales": [
                ("Total del proyecto", dinero(proyecto["total"])),
                ("Pagado hasta este cobro", dinero(pagado)),
                ("Saldo pendiente", dinero(max(0, round(proyecto["total"] - pagado, 2)))),
            ],
            "registrado_por": pago["registrado_por"],
        })
        self.con.execute("UPDATE pagos SET factura = ? WHERE id = ?", (contenido, pago_id))

    def pdf(self, pago_id: int) -> bytes:
        """La factura del pago; si el cobro es de antes de que existieran, se genera la primera vez."""
        if self.obtener_por_id(pago_id)["factura"] is None:
            self.guardar_factura(pago_id)
        return self.obtener_por_id(pago_id)["factura"]

    def comprobantes(self) -> list[dict]:
        """Todos los cobros (pagos, anticipos y ventas) con su nota del sistema, del más reciente al más viejo."""
        filas = self.con.execute(
            """
            SELECT 'pago' AS origen, (SELECT f.numero FROM facturas_sar f WHERE f.pago_id = p.id) AS numero_factura,
                   p.id AS id, p.tipo AS tipo, p.fecha AS fecha, p.monto AS monto, p.metodo AS metodo,
                   p.pagador_nombres, p.pagador_apellidos, p.pagador_identidad AS identidad,
                   'Proyecto #' || p.orden_id || ' · ' || v.placa || ' · ' || v.marca || ' ' || v.modelo AS concepto,
                   p.orden_id, c.nombre AS cliente, p.registrado_por,
                   COALESCE((SELECT m.descripcion FROM movimientos m WHERE m.pago_id = p.id ORDER BY m.id LIMIT 1),
                            CASE p.tipo WHEN 'anticipo' THEN 'Anticipo' ELSE 'Pago' END || ' del proyecto #' || p.orden_id) AS nota
            FROM pagos p JOIN ordenes_servicio o ON o.id = p.orden_id JOIN vehiculos v ON v.id = o.vehiculo_id
                 JOIN clientes c ON c.id = v.cliente_id
            UNION ALL
            SELECT 'venta', (SELECT f.numero FROM facturas_sar f WHERE f.venta_id = x.id),
                   x.id, 'venta', x.fecha, x.total, x.metodo,
                   x.pagador_nombres, x.pagador_apellidos, x.pagador_identidad,
                   r.nombre || ' × ' || x.cantidad, NULL, NULL, x.registrado_por,
                   COALESCE((SELECT m.descripcion FROM movimientos m WHERE m.venta_id = x.id ORDER BY m.id LIMIT 1),
                            'Venta de ' || r.nombre || ' × ' || x.cantidad)
            FROM ventas x JOIN repuestos r ON r.id = x.repuesto_id
            ORDER BY fecha DESC, id DESC
            """
        ).fetchall()
        comprobantes = []
        for fila in filas:
            c = dict(fila)
            letra, ruta = ("P", "pagos") if c.pop("origen") == "pago" else ("V", "ventas")
            c["numero"] = c.pop("numero_factura") or f"{letra}-{c['id']:06d}"
            c["pagador"] = nombre_pagador(c)
            c["pdf"] = f"/{ruta}/{c['id']}/pdf"
            comprobantes.append(c)
        return comprobantes

    def anular(self, pago_id: int, usuario: str) -> None:
        pago = self.obtener_por_id(pago_id)
        factura = RepositorioFacturacion(self.con).de_pago(pago_id)
        RepositorioFacturacion(self.con).anular_de_pago(pago_id, f"Pago anulado por {usuario}")
        codigo = RepositorioDescuento(self.con).liberar_de_pago(pago_id)
        self.eliminar(pago_id)
        RepositorioMovimiento(self.con).registrar(
            "pago_anulado",
            f"Se anuló un {pago['tipo']} de L {pago['monto']:,.2f} del proyecto #{pago['orden_id']}"
            + (f" · factura {factura['numero']} anulada" if factura else "")
            + (f" · el código {codigo} vuelve a estar disponible" if codigo else ""),
            monto=-pago["monto"], orden_id=pago["orden_id"], usuario=usuario,
        )

    @staticmethod
    def _con_saldo(fila: sqlite3.Row) -> dict:
        cobro = dict(fila)
        cobro["total"] = round(cobro["total"], 2)
        cobro["pagado"] = round(cobro["pagado"], 2)
        cobro["saldo"] = round(cobro["total"] - cobro["pagado"], 2)
        if cobro["saldo"] <= 0 and cobro["pagado"] > 0:
            cobro["estado_pago"] = "pagado"
        elif cobro["pagado"] > 0:
            cobro["estado_pago"] = "parcial"
        else:
            cobro["estado_pago"] = "pendiente"
        # La deuda corre desde que el trabajo quedó listo (antes solo se aceptan anticipos)
        cobro["deuda_desde"], cobro["dias_retraso"], cobro["meses_retraso"] = None, 0, 0
        if cobro["saldo"] > 0 and cobro["estado"] in ("listo", "entregado"):
            desde = date.fromisoformat(cobro["fecha_listo"] or cobro["fecha_limite"] or cobro["fecha_ingreso"])
            hoy = date.today()
            cobro["deuda_desde"] = desde
            cobro["dias_retraso"] = max(0, (hoy - desde).days)
            cobro["meses_retraso"] = max(0, meses_completos(desde, hoy))
        cobro.pop("fecha_limite")
        return cobro


class RepositorioMensaje(RepositorioBase):
    """Mensajería entre recepción y los mecánicos. Cada mensaje pertenece a la conversación de un
    mecánico; «direccion» dice si lo envió recepción (a_mecanico) o el mecánico (a_recepcion)."""

    tabla = "mensajes"
    columnas = ("mecanico_id", "remitente", "asunto", "texto", "orden_id", "direccion", "peticion_id")
    no_encontrado = "Mensaje no encontrado"

    CONSULTA_COMPLETA = (
        "SELECT x.*, m.nombre AS mecanico, pe.recibida_en FROM mensajes x "
        "JOIN mecanicos m ON m.id = x.mecanico_id LEFT JOIN peticiones pe ON pe.id = x.peticion_id"
    )

    def enviar(self, mecanico_ids: list[int], datos: dict, remitente: str) -> list[dict]:
        """Recepción manda el mismo mensaje a cada mecánico de la lista."""
        if datos.get("orden_id") is not None:
            RepositorioOrden(self.con).obtener_por_id(datos["orden_id"])
        enviados = []
        for mecanico_id in dict.fromkeys(mecanico_ids):
            RepositorioMecanico(self.con).obtener_por_id(mecanico_id)
            mensaje = self.crear({**datos, "mecanico_id": mecanico_id, "remitente": remitente})
            enviados.append(self.obtener_completo(mensaje["id"]))
        return enviados

    def escribir_a_recepcion(self, mecanico_id: int, datos: dict) -> dict:
        """Un mecánico le escribe a recepción; solo puede hacerlo mientras tenga un proyecto activo."""
        if mecanico_id not in RepositorioOrden(self.con).ocupados():
            raise HTTPException(
                status_code=403, detail="Solo puede escribir a recepción mientras tenga un proyecto activo"
            )
        if datos.get("orden_id") is not None:
            RepositorioTrabajos(self.con, mecanico_id).obtener(datos["orden_id"])
        nombre = RepositorioMecanico(self.con).obtener_por_id(mecanico_id)["nombre"]
        mensaje = self.crear({**datos, "mecanico_id": mecanico_id, "remitente": nombre, "direccion": "a_recepcion"})
        return self.obtener_completo(mensaje["id"])

    def listar(self, mecanico_id: int | None = None, direccion: str | None = None) -> list[dict]:
        filtros = {"x.mecanico_id": mecanico_id, "x.direccion": direccion}
        filtros = {campo: valor for campo, valor in filtros.items() if valor is not None}
        where = " AND ".join(f"{campo} = ?" for campo in filtros)
        filas = self.con.execute(
            self.CONSULTA_COMPLETA + (f" WHERE {where}" if where else "") + " ORDER BY x.id DESC",
            list(filtros.values()),
        ).fetchall()
        return [dict(fila) for fila in filas]

    def obtener_completo(self, mensaje_id: int) -> dict:
        self.obtener_por_id(mensaje_id)
        return dict(self.con.execute(self.CONSULTA_COMPLETA + " WHERE x.id = ?", (mensaje_id,)).fetchone())

    def marcar_leido(self, mensaje_id: int, mecanico_id: int) -> None:
        """El mecánico marca como leído un mensaje que le mandó recepción."""
        mensaje = self.obtener_por_id(mensaje_id)
        # Un mensaje de otro mecánico, o uno que él mismo envió, responde como si no existiera
        if mensaje["mecanico_id"] != mecanico_id or mensaje["direccion"] != "a_mecanico":
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        self.con.execute("UPDATE mensajes SET leido = 1 WHERE id = ?", (mensaje_id,))

    def marcar_todos(self, mecanico_id: int) -> int:
        return self.con.execute(
            "UPDATE mensajes SET leido = 1 WHERE mecanico_id = ? AND direccion = 'a_mecanico' AND leido = 0",
            (mecanico_id,),
        ).rowcount

    def marcar_leido_por_recepcion(self, mensaje_id: int) -> None:
        if self.obtener_por_id(mensaje_id)["direccion"] != "a_recepcion":
            raise HTTPException(status_code=400, detail="Ese mensaje lo envió recepción")
        self.con.execute("UPDATE mensajes SET leido = 1 WHERE id = ?", (mensaje_id,))


class RepositorioVenta(RepositorioBase):
    """Venta de un repuesto suelto (producto individual), sin proyecto de taller."""

    tabla = "ventas"
    columnas = ("repuesto_id", "cantidad", "precio_unitario", "total", *COLUMNAS_PAGADOR, "registrado_por")
    no_encontrado = "Venta no encontrada"

    CONSULTA_COMPLETA = (
        "SELECT x.id, x.repuesto_id, x.cantidad, x.precio_unitario, x.total, x.registrado_por, x.fecha, "
        + ", ".join("x." + c for c in COLUMNAS_PAGADOR)
        + f", r.nombre AS repuesto, {FACTURA_DE_VENTA} FROM ventas x JOIN repuestos r ON r.id = x.repuesto_id"
    )

    def vender(self, datos: dict, usuario: str) -> dict:
        RepositorioCaja(self.con).exigir_abierta()
        repuesto = RepositorioRepuesto(self.con).obtener_por_id(datos["repuesto_id"])
        if repuesto["existencia"] < datos["cantidad"]:
            raise HTTPException(
                status_code=400, detail=f"No hay existencia suficiente: quedan {repuesto['existencia']}"
            )
        bruto = round(repuesto["precio"] * datos["cantidad"], 2)
        codigo, descuento = None, 0.0
        if datos.get("codigo_descuento"):
            codigo, descuento = RepositorioDescuento(self.con).canjear(datos["codigo_descuento"], base=bruto, tope=bruto, usuario=usuario)
        total = round(bruto - descuento, 2)
        if total <= 0:
            raise HTTPException(status_code=400, detail="El descuento no puede cubrir toda la venta")
        self.con.execute(
            "UPDATE repuestos SET existencia = existencia - ? WHERE id = ?", (datos["cantidad"], repuesto["id"])
        )
        venta = self.crear(
            {**datos, "precio_unitario": repuesto["precio"], "total": total, "registrado_por": usuario}
        )
        factura = RepositorioFacturacion(self.con).emitir(
            cliente_nombre=nombre_pagador(datos), cliente_rtn=datos.get("cliente_rtn"), descripcion=repuesto["nombre"],
            subtotal=bruto, descuento=descuento, codigo=codigo["codigo"] if codigo else None,
            venta_id=venta["id"], fecha=venta["fecha"],
        )
        if codigo:
            RepositorioDescuento(self.con).anotar_factura(codigo["id"], factura["numero"], venta_id=venta["id"])
        RepositorioMovimiento(self.con).registrar(
            "venta",
            f"Venta de {repuesto['nombre']} × {datos['cantidad']} · "
            f"{datos['pagador_nombres']} {datos['pagador_apellidos']} · {datos['metodo']} · factura {factura['numero']}"
            + (f" · código {codigo['codigo']}: L {descuento:,.2f} de descuento" if codigo else ""),
            monto=total, cantidad=datos["cantidad"], repuesto_id=repuesto["id"], usuario=usuario, venta_id=venta["id"],
        )
        self.guardar_factura(venta["id"])
        return self.obtener_completa(venta["id"])

    def guardar_factura(self, venta_id: int) -> None:
        venta = self.obtener_completa(venta_id)
        factura = RepositorioFacturacion(self.con).de_venta(venta_id)
        if factura is not None:
            contenido = pdf_factura_sar(factura, venta, [], cantidad=venta["cantidad"], precio=venta["precio_unitario"])
            self.con.execute("UPDATE ventas SET factura = ? WHERE id = ?", (contenido, venta_id))
            return
        contenido = comprobante_pdf({
            "tipo": "venta",
            "numero": f"V-{venta_id:06d}",
            "fecha": venta["fecha"],
            "monto": venta["total"],
            "pagador": nombre_pagador(venta),
            "identidad": venta["pagador_identidad"],
            "correo": venta["pagador_correo"],
            "concepto": [
                ("Producto", venta["repuesto"]),
                ("Tipo de cobro", "Venta de producto individual"),
            ],
            "detalle": [[venta["repuesto"], str(venta["cantidad"]), dinero(venta["precio_unitario"]), dinero(venta["total"])]],
            "forma": forma_de_pago(venta),
            "registrado_por": venta["registrado_por"],
        })
        self.con.execute("UPDATE ventas SET factura = ? WHERE id = ?", (contenido, venta_id))

    def pdf(self, venta_id: int) -> bytes:
        if self.obtener_por_id(venta_id)["factura"] is None:
            self.guardar_factura(venta_id)
        return self.obtener_por_id(venta_id)["factura"]

    def listar(self) -> list[dict]:
        return [dict(fila) for fila in self.con.execute(self.CONSULTA_COMPLETA + " ORDER BY x.id DESC")]

    def obtener_completa(self, venta_id: int) -> dict:
        self.obtener_por_id(venta_id)
        return dict(self.con.execute(self.CONSULTA_COMPLETA + " WHERE x.id = ?", (venta_id,)).fetchone())


class RepositorioMovimiento(RepositorioBase):
    """Historial de movimientos: pagos, ventas, solicitudes aceptadas y repuestos usados o devueltos."""

    tabla = "movimientos"
    columnas = ("tipo", "descripcion", "monto", "cantidad", "repuesto_id", "orden_id", "usuario", "pago_id", "venta_id")
    no_encontrado = "Movimiento no encontrado"

    def registrar(self, tipo: str, descripcion: str, **campos) -> None:
        self.crear({"tipo": tipo, "descripcion": descripcion, **campos})

    def listar(self, tipos: list[str] | None = None, limite: int = 500) -> list[dict]:
        where = f" WHERE x.tipo IN ({', '.join('?' for _ in tipos)})" if tipos else ""
        filas = self.con.execute(
            "SELECT x.*, r.nombre AS repuesto FROM movimientos x LEFT JOIN repuestos r ON r.id = x.repuesto_id"
            + where + " ORDER BY x.fecha DESC, x.id DESC LIMIT ?",
            [*(tipos or []), limite],
        ).fetchall()
        return [dict(fila) for fila in filas]


class RepositorioTaller(RepositorioBase):
    """Sedes del taller. Cada mecánico trabaja en una."""

    tabla = "talleres"
    columnas = ("nombre", "ubicacion", "direccion", "telefono", "encargado", "horario", "capacidad", "activo")
    no_encontrado = "Taller no encontrado"

    CONSULTA = """
        SELECT t.*, (SELECT COUNT(*) FROM mecanicos m WHERE m.taller_id = t.id AND m.activo = 1) AS mecanicos
        FROM talleres t
    """

    def listar(self) -> list[dict]:
        return [dict(fila) for fila in self.con.execute(self.CONSULTA + " ORDER BY t.id").fetchall()]

    def obtener_completo(self, taller_id: int) -> dict:
        self.obtener_por_id(taller_id)
        return dict(self.con.execute(self.CONSULTA + " WHERE t.id = ?", (taller_id,)).fetchone())

    def eliminar(self, taller_id: int) -> None:
        self.obtener_por_id(taller_id)
        if self.con.execute("SELECT 1 FROM mecanicos WHERE taller_id = ?", (taller_id,)).fetchone():
            raise HTTPException(
                status_code=400, detail="El taller tiene mecánicos: cámbielos de taller antes de eliminarlo"
            )
        self.con.execute("DELETE FROM talleres WHERE id = ?", (taller_id,))


class RepositorioTarea(RepositorioBase):
    """Tareas de los auxiliares de operaciones y traslado.

    pendiente → (el auxiliar la acepta) → aceptada → (la termina) → realizada.
    Una tarea sin auxiliar le aparece a todos; la toma el primero que la acepte.
    """

    tabla = "tareas"
    columnas = (
        "tipo", "titulo", "detalle", "taller_id", "orden_id", "vehiculo_id", "repuesto_id", "cantidad",
        "peticion_id", "asignado_a", "creada_por",
    )
    no_encontrado = "Tarea no encontrada"

    CONSULTA = """
        SELECT t.*, ta.nombre AS taller, ta.direccion AS taller_direccion, v.placa,
               v.marca || ' ' || v.modelo AS vehiculo, r.nombre AS repuesto,
               COALESCE(u.nombre, u.username) AS auxiliar
        FROM tareas t
        LEFT JOIN talleres ta ON ta.id = t.taller_id
        LEFT JOIN vehiculos v ON v.id = t.vehiculo_id
        LEFT JOIN repuestos r ON r.id = t.repuesto_id
        LEFT JOIN usuarios u ON u.id = t.asignado_a
    """
    ORDEN = " ORDER BY CASE t.estado WHEN 'pendiente' THEN 0 WHEN 'aceptada' THEN 1 ELSE 2 END, t.id DESC"

    def listar(self, estado: str | None = None) -> list[dict]:
        donde, valores = (" WHERE t.estado = ?", [estado]) if estado else ("", [])
        return [dict(fila) for fila in self.con.execute(self.CONSULTA + donde + self.ORDEN, valores).fetchall()]

    def de_auxiliar(self, usuario_id: int) -> list[dict]:
        """Las tareas del auxiliar y las pendientes que todavía no tienen a nadie."""
        filas = self.con.execute(
            self.CONSULTA + " WHERE t.asignado_a = ? OR (t.asignado_a IS NULL AND t.estado = 'pendiente')" + self.ORDEN,
            (usuario_id,),
        ).fetchall()
        return [dict(fila) for fila in filas]

    def obtener_completa(self, tarea_id: int) -> dict:
        self.obtener_por_id(tarea_id)
        return dict(self.con.execute(self.CONSULTA + " WHERE t.id = ?", (tarea_id,)).fetchone())

    def auxiliares(self) -> list[dict]:
        filas = self.con.execute(
            """
            SELECT u.id, u.username, u.nombre,
                   (SELECT t.id FROM tareas t WHERE t.asignado_a = u.id AND t.estado = 'aceptada' ORDER BY t.id LIMIT 1) AS tarea_en_curso,
                   (SELECT t.titulo FROM tareas t WHERE t.asignado_a = u.id AND t.estado = 'aceptada' ORDER BY t.id LIMIT 1) AS titulo_en_curso
            FROM usuarios u WHERE u.rol = 'auxiliar' ORDER BY COALESCE(u.nombre, u.username)
            """
        ).fetchall()
        return [dict(fila) for fila in filas]

    def crear_de_recepcion(self, datos: dict, usuario: str) -> dict:
        """Recepción asigna una tarea: recibir producto nuevo, traer o llevar un vehículo, u otra."""
        if datos.get("asignado_a") is not None and not self.con.execute(
            "SELECT 1 FROM usuarios WHERE id = ? AND rol = 'auxiliar'", (datos["asignado_a"],)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Auxiliar no encontrado")
        taller = RepositorioTaller(self.con).obtener_por_id(datos["taller_id"]) if datos.get("taller_id") else None
        if datos.get("orden_id") is not None:
            orden = RepositorioOrden(self.con).obtener_por_id(datos["orden_id"])
            datos["vehiculo_id"] = datos.get("vehiculo_id") or orden["vehiculo_id"]
        vehiculo = RepositorioVehiculo(self.con).obtener_por_id(datos["vehiculo_id"]) if datos.get("vehiculo_id") else None
        repuesto = RepositorioRepuesto(self.con).obtener_por_id(datos["repuesto_id"]) if datos.get("repuesto_id") else None
        if not datos.get("titulo"):
            auto = f"{vehiculo['placa']} ({vehiculo['marca']} {vehiculo['modelo']})" if vehiculo else ""
            datos["titulo"] = {
                "recibir_producto": lambda: f"Recibir {repuesto['nombre']} × {datos['cantidad']} del proveedor",
                "traer_vehiculo": lambda: f"Traer {auto} al {taller['nombre']}",
                "llevar_vehiculo": lambda: f"Llevar {auto} del {taller['nombre']} al cliente",
            }[datos["tipo"]]()
        tarea = self.crear({**datos, "creada_por": usuario})
        return self.obtener_completa(tarea["id"])

    def cancelar(self, tarea_id: int) -> None:
        tarea = self.obtener_por_id(tarea_id)
        if tarea["estado"] != "pendiente":
            raise HTTPException(status_code=400, detail="Solo se cancela una tarea que nadie ha aceptado")
        if tarea["peticion_id"] is not None:
            raise HTTPException(
                status_code=400, detail="La entrega de una pieza aprobada no se cancela: el mecánico la está esperando"
            )
        self.con.execute("DELETE FROM tareas WHERE id = ?", (tarea_id,))

    def aceptar(self, tarea_id: int, usuario_id: int) -> dict:
        tarea = self._visible(tarea_id, usuario_id)
        if tarea["estado"] != "pendiente":
            raise HTTPException(status_code=400, detail="Esta tarea ya fue aceptada")
        self.con.execute(
            "UPDATE tareas SET asignado_a = ?, estado = 'aceptada', aceptada_en = datetime('now', 'localtime') WHERE id = ?",
            (usuario_id, tarea_id),
        )
        return self.obtener_completa(tarea_id)

    def realizar(self, tarea_id: int, usuario_id: int, nota: str | None) -> dict:
        """El auxiliar la marca como realizada. Si era recibir producto, entra al almacén."""
        tarea = self._visible(tarea_id, usuario_id)
        if tarea["estado"] != "aceptada" or tarea["asignado_a"] != usuario_id:
            raise HTTPException(status_code=400, detail="Primero acepte la tarea en su bandeja")
        if tarea["tipo"] == "recibir_producto" and tarea["repuesto_id"] is not None:
            self.con.execute(
                "UPDATE repuestos SET existencia = existencia + ? WHERE id = ?", (tarea["cantidad"], tarea["repuesto_id"])
            )
        self.con.execute(
            "UPDATE tareas SET estado = 'realizada', nota = ?, realizada_en = datetime('now', 'localtime') WHERE id = ?",
            (nota, tarea_id),
        )
        return self.obtener_completa(tarea_id)

    def _visible(self, tarea_id: int, usuario_id: int) -> dict:
        """Una tarea de otro auxiliar responde como si no existiera."""
        tarea = self.obtener_por_id(tarea_id)
        if tarea["asignado_a"] not in (None, usuario_id):
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        return tarea


class RepositorioProveedor(RepositorioBase):
    """Proveedores (las «productoras») a los que se les piden productos nuevos."""

    tabla = "proveedores"
    columnas = ("nombre", "contacto", "correo", "telefono", "direccion", "productos", "activo")
    no_encontrado = "Proveedor no encontrado"

    CONSULTA = """
        SELECT p.*, (SELECT COUNT(*) FROM pedidos x WHERE x.proveedor_id = p.id) AS pedidos,
               (SELECT COUNT(*) FROM pedidos x WHERE x.proveedor_id = p.id AND x.estado = 'en_camino') AS en_camino
        FROM proveedores p
    """

    def listar(self) -> list[dict]:
        return [dict(fila) for fila in self.con.execute(self.CONSULTA + " ORDER BY p.nombre").fetchall()]

    def obtener_completo(self, proveedor_id: int) -> dict:
        self.obtener_por_id(proveedor_id)
        return dict(self.con.execute(self.CONSULTA + " WHERE p.id = ?", (proveedor_id,)).fetchone())

    def eliminar(self, proveedor_id: int) -> None:
        self.obtener_por_id(proveedor_id)
        if self.con.execute("SELECT 1 FROM pedidos WHERE proveedor_id = ?", (proveedor_id,)).fetchone():
            raise HTTPException(
                status_code=400, detail="El proveedor tiene pedidos en el historial: desmárquelo como activo"
            )
        self.con.execute("DELETE FROM proveedores WHERE id = ?", (proveedor_id,))


class RepositorioPedido(RepositorioBase):
    """Pedidos de producto nuevo: pedido → en camino → recibido por la administración.

    La tanda y el costo de cada producto los pone el proveedor en su factura: se registran una sola vez y
    desde ahí no cambian. Con la factura, el pedido se paga y queda un comprobante para la firma de quien lo pidió.
    """

    tabla = "pedidos"
    columnas = ("proveedor_id", "notas", "creado_por")
    no_encontrado = "Pedido no encontrado"

    CONSULTA = """
        SELECT x.id, x.proveedor_id, x.estado, x.notas, x.creado_por, x.fecha, x.factura_proveedor,
               x.fecha_envio, x.fecha_estimada,
               x.recibido_por, x.fecha_recibido, x.factura_en, x.pagado_por, x.fecha_pago, x.metodo_pago,
               p.nombre AS proveedor, p.correo AS proveedor_correo, p.contacto, p.telefono,
               COALESCE(NULLIF(u.nombre, ''), x.creado_por) AS creado_por_nombre, u.rol AS creado_por_rol,
               COALESCE(NULLIF(v.nombre, ''), x.pagado_por) AS pagado_por_nombre
        FROM pedidos x JOIN proveedores p ON p.id = x.proveedor_id
        LEFT JOIN usuarios u ON u.username = x.creado_por
        LEFT JOIN usuarios v ON v.username = x.pagado_por
    """

    @staticmethod
    def codigo(pedido_id: int) -> str:
        return f"PED-{pedido_id:06d}"

    def listar(self, estado: str | None = None) -> list[dict]:
        donde, valores = (" WHERE x.estado = ?", [estado]) if estado else ("", [])
        filas = self.con.execute(self.CONSULTA + donde + " ORDER BY x.fecha DESC, x.id DESC", valores).fetchall()
        return [self._completar(dict(fila)) for fila in filas]

    def obtener_completo(self, pedido_id: int) -> dict:
        self.obtener_por_id(pedido_id)
        return self._completar(dict(self.con.execute(self.CONSULTA + " WHERE x.id = ?", (pedido_id,)).fetchone()))

    def _completar(self, pedido: dict) -> dict:
        pedido["codigo"] = self.codigo(pedido["id"])
        pedido["productos"] = [dict(f) for f in self.con.execute(
            """
            SELECT d.*, COALESCE((SELECT SUM(n.cantidad) FROM danos_pedido n WHERE n.detalle_id = d.id), 0) AS danados
            FROM detalle_pedido d WHERE d.pedido_id = ? ORDER BY d.id
            """,
            (pedido["id"],),
        )]
        for d in pedido["productos"]:
            d["total"] = round(d["costo_unitario"] * d["cantidad"], 2) if d["costo_unitario"] else None
        pedido["danos"] = self._danos("WHERE n.pedido_id = ?", (pedido["id"],))
        pedido["total"] = round(sum(d["total"] or 0 for d in pedido["productos"]), 2)
        pedido["pagado"] = pedido["fecha_pago"] is not None
        return pedido

    def _danos(self, donde: str, valores: tuple) -> list[dict]:
        filas = self.con.execute(
            f"""
            SELECT n.id, n.pedido_id, n.detalle_id, n.cantidad, n.descripcion, n.reportado_por, n.fecha,
                   d.producto, d.codigo, d.tanda
            FROM danos_pedido n JOIN detalle_pedido d ON d.id = n.detalle_id {donde} ORDER BY n.id
            """,
            valores,
        ).fetchall()
        return [{**dict(f), "numero": f"DAN-{f['id']:06d}"} for f in filas]

    def crear_pedido(self, datos: dict, usuario: str) -> dict:
        proveedor = RepositorioProveedor(self.con).obtener_por_id(datos["proveedor_id"])
        if not proveedor["activo"]:
            raise HTTPException(status_code=400, detail="Ese proveedor no está activo")
        # El código, la tanda y el costo salen de los datos del proveedor en el almacén y ya no se cambian.
        # Un producto nuevo recibe su código (NVO-00001…); su tanda y su costo llegan en la factura.
        productos = []
        for producto in datos["productos"]:
            if producto["repuesto_id"] is not None:
                repuesto = RepositorioRepuesto(self.con).obtener_por_id(producto["repuesto_id"])
                producto = {**producto, "producto": repuesto["nombre"], "precio_venta": None,
                            "codigo": repuesto["codigo"] or f"REP-{repuesto['id']:04d}",
                            "tanda": repuesto["tanda"], "costo_unitario": repuesto["costo"]}
            else:
                producto = {**producto, "codigo": None, "tanda": None, "costo_unitario": None}
            productos.append(producto)
        pedido = self.crear({"proveedor_id": proveedor["id"], "notas": datos.get("notas"), "creado_por": usuario})
        for producto in productos:
            cursor = self.con.execute(
                """
                INSERT INTO detalle_pedido (pedido_id, repuesto_id, producto, codigo, tanda, cantidad, costo_unitario, precio_venta)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (pedido["id"], producto["repuesto_id"], producto["producto"], producto["codigo"] or "", producto["tanda"],
                 producto["cantidad"], producto["costo_unitario"], producto["precio_venta"]),
            )
            if producto["codigo"] is None:
                self.con.execute("UPDATE detalle_pedido SET codigo = printf('NVO-%05d', id) WHERE id = ?", (cursor.lastrowid,))
        self._cerrar_factura_si_completa(pedido["id"])
        self._pagar_si_tiene_total(pedido["id"], usuario)
        return self.obtener_completo(pedido["id"])

    def en_camino(self, pedido_id: int, datos: dict, usuario: str) -> dict:
        """El proveedor lo despachó: se anota cuándo llega (se puede corregir mientras viene en camino) y,
        si ya vino, su factura. El transporte lo maneja el proveedor. El número de factura ya no cambia cuando la factura está registrada."""
        pedido = self.obtener_por_id(pedido_id)
        if pedido["estado"] == "recibido":
            raise HTTPException(status_code=400, detail="Este pedido ya se recibió")
        if datos.get("productos") and pedido["factura_en"]:
            raise HTTPException(status_code=400, detail=FACTURA_CERRADA)
        fecha_estimada = datos["fecha_estimada"].isoformat() if datos.get("fecha_estimada") else None
        self.con.execute(
            """
            UPDATE pedidos SET estado = 'en_camino', fecha_estimada = ?,
                   factura_proveedor = CASE WHEN factura_en IS NULL THEN ? ELSE factura_proveedor END,
                   fecha_envio = COALESCE(fecha_envio, datetime('now', 'localtime'))
            WHERE id = ?
            """,
            (fecha_estimada, datos.get("factura_proveedor"), pedido_id),
        )
        if datos.get("productos"):
            return self.registrar_factura(pedido_id, {"factura_proveedor": datos.get("factura_proveedor"), "productos": datos["productos"]}, usuario)
        self.guardar_pdf(pedido_id)
        return self.obtener_completo(pedido_id)

    def _cerrar_factura_si_completa(self, pedido_id: int) -> None:
        """Con la tanda y el costo de todos los productos, el pedido ya tiene su total y no cambia."""
        self.con.execute(
            """
            UPDATE pedidos SET factura_en = datetime('now', 'localtime')
            WHERE id = ? AND factura_en IS NULL AND NOT EXISTS (
                SELECT 1 FROM detalle_pedido d WHERE d.pedido_id = pedidos.id AND (d.tanda IS NULL OR d.costo_unitario IS NULL))
            """,
            (pedido_id,),
        )

    def _pagar_si_tiene_total(self, pedido_id: int, usuario: str) -> None:
        """Las compras se pagan directo con el dinero de la empresa en cuanto se conoce el total."""
        pedido = self.obtener_por_id(pedido_id)
        if pedido["factura_en"] and not pedido["fecha_pago"]:
            self.pagar(pedido_id, usuario)
        else:
            self.guardar_pdf(pedido_id)

    def registrar_factura(self, pedido_id: int, datos: dict, usuario: str) -> dict:
        """La factura del proveedor trae la tanda y el costo de los productos nuevos (los demás ya los tienen). Una sola vez."""
        pedido = self.obtener_completo(pedido_id)
        if pedido["factura_en"]:
            raise HTTPException(status_code=400, detail=FACTURA_CERRADA)
        faltan = {d["id"] for d in pedido["productos"] if d["tanda"] is None or d["costo_unitario"] is None}
        en_factura = [p["detalle_id"] for p in datos["productos"]]
        if sorted(en_factura) != sorted(faltan):
            raise HTTPException(status_code=400, detail="La factura tiene que traer la tanda y el costo de cada producto nuevo del pedido, una vez cada uno")
        for producto in datos["productos"]:
            self.con.execute(
                "UPDATE detalle_pedido SET tanda = ?, costo_unitario = ? WHERE id = ? AND pedido_id = ?",
                (producto["tanda"], round(producto["costo_unitario"], 2), producto["detalle_id"], pedido_id),
            )
        self.con.execute(
            """
            UPDATE pedidos SET factura_en = datetime('now', 'localtime'),
                   factura_proveedor = COALESCE(?, factura_proveedor) WHERE id = ?
            """,
            (datos.get("factura_proveedor"), pedido_id),
        )
        self._pagar_si_tiene_total(pedido_id, usuario)
        return self.obtener_completo(pedido_id)

    def pagar(self, pedido_id: int, usuario: str) -> dict:
        """Se le paga al proveedor con el dinero de la empresa y queda el comprobante para firmar."""
        pedido = self.obtener_por_id(pedido_id)
        if not pedido["factura_en"]:
            raise HTTPException(status_code=400, detail="Antes de pagar registre la factura del proveedor: la tanda y el costo de cada producto")
        if pedido["fecha_pago"]:
            raise HTTPException(status_code=400, detail="Este pedido ya está pagado")
        self.con.execute(
            "UPDATE pedidos SET pagado_por = ?, fecha_pago = datetime('now', 'localtime'), metodo_pago = NULL WHERE id = ?",
            (usuario, pedido_id),
        )
        completo = self.obtener_completo(pedido_id)
        self.con.execute(
            "UPDATE pedidos SET comprobante_pago = ? WHERE id = ?",
            (pago_pedido_pdf({**completo, "numero": self.numero_pago(pedido_id)}), pedido_id),
        )
        self.guardar_pdf(pedido_id)
        return completo

    @staticmethod
    def numero_pago(pedido_id: int) -> str:
        return f"PAG-{pedido_id:06d}"

    def comprobante_de_pago(self, pedido_id: int) -> bytes:
        pedido = self.obtener_por_id(pedido_id)
        if not pedido["fecha_pago"]:
            raise HTTPException(status_code=400, detail="Este pedido todavía no se ha pagado")
        return pedido["comprobante_pago"]

    def hoja_del_mes(self, mes: str) -> bytes:
        """Todo lo comprado en el mes («2026-11»), producto por producto, con el total a pagar y lo pagado."""
        pedidos = [self._completar(dict(f)) for f in self.con.execute(
            self.CONSULTA + " WHERE substr(x.fecha, 1, 7) = ? ORDER BY x.fecha, x.id", (mes,))]
        filas = [
            [p["fecha"], p["codigo"], p["proveedor"], p["factura_proveedor"], d["producto"], d["codigo"], d["tanda"],
             d["cantidad"], d["costo_unitario"], d["total"], ESTADOS_PEDIDO[p["estado"]],
             p["fecha_pago"] or "Pendiente", PAGO_EMPRESA if p["fecha_pago"] else "", p["creado_por_nombre"]]
            for p in pedidos for d in p["productos"]
        ]
        total = round(sum(p["total"] for p in pedidos), 2)
        pagado = round(sum(p["total"] for p in pedidos if p["pagado"]), 2)
        pie = [["", "", "", "", "", "", "", "", "Total del mes", total], ["", "", "", "", "", "", "", "", "Pagado", pagado],
               ["", "", "", "", "", "", "", "", "Por pagar", round(total - pagado, 2)]]
        return hoja_xlsx(
            f"Compras {mes}",
            ["Fecha", "Pedido", "Proveedor", "Factura", "Producto", "Código", "Tanda", "Cantidad", "Costo unitario (L)",
             "Total (L)", "Estado", "Pagado el", "Pagado con", "Pidió"],
            filas, pie=pie,
        )

    def recibir(self, pedido_id: int, usuario: str) -> dict:
        """La administración confirma que llegó: el producto entra al almacén (los nuevos se crean)."""
        pedido = self.obtener_completo(pedido_id)
        if pedido["estado"] == "recibido":
            raise HTTPException(status_code=400, detail="Este pedido ya se recibió")
        for producto in pedido["productos"]:
            if producto["repuesto_id"] is not None and self.con.execute(
                "SELECT 1 FROM repuestos WHERE id = ?", (producto["repuesto_id"],)
            ).fetchone():
                self.con.execute(
                    "UPDATE repuestos SET existencia = existencia + ?, costo = COALESCE(?, costo), tanda = COALESCE(?, tanda) WHERE id = ?",
                    (producto["cantidad"], producto["costo_unitario"], producto["tanda"], producto["repuesto_id"]),
                )
            else:
                nuevo_repuesto = RepositorioRepuesto(self.con).crear({
                    "nombre": producto["producto"],
                    "precio": producto["precio_venta"] or producto["costo_unitario"] or 1,
                    "existencia": producto["cantidad"],
                    "costo": producto["costo_unitario"],
                    "tanda": producto["tanda"],
                })
                self.con.execute(
                    "UPDATE detalle_pedido SET repuesto_id = ? WHERE id = ?", (nuevo_repuesto["id"], producto["id"])
                )
                # El producto nuevo se queda con el código con el que se pidió (si nadie más lo usa)
                if not self.con.execute("SELECT 1 FROM repuestos WHERE codigo = ?", (producto["codigo"],)).fetchone():
                    self.con.execute("UPDATE repuestos SET codigo = ? WHERE id = ?", (producto["codigo"], nuevo_repuesto["id"]))
        self.con.execute(
            "UPDATE pedidos SET estado = 'recibido', recibido_por = ?, fecha_recibido = datetime('now', 'localtime') WHERE id = ?",
            (usuario, pedido_id),
        )
        self.guardar_pdf(pedido_id)
        return self.obtener_completo(pedido_id)

    def reportar_dano(self, pedido_id: int, datos: dict, usuario: str) -> dict:
        """Producto que llegó dañado: se descuenta del almacén y queda el reporte para el proveedor."""
        pedido = self.obtener_completo(pedido_id)
        if pedido["estado"] != "recibido":
            raise HTTPException(status_code=400, detail="Primero marque el pedido como recibido")
        producto = next((p for p in pedido["productos"] if p["id"] == datos["detalle_id"]), None)
        if producto is None:
            raise HTTPException(status_code=404, detail="Ese producto no es de este pedido")
        disponibles = producto["cantidad"] - producto["danados"]
        if datos["cantidad"] > disponibles:
            raise HTTPException(status_code=400, detail=f"Solo quedan {disponibles} sin reportar de ese producto")
        cursor = self.con.execute(
            "INSERT INTO danos_pedido (pedido_id, detalle_id, cantidad, descripcion, reportado_por) VALUES (?, ?, ?, ?, ?)",
            (pedido_id, producto["id"], datos["cantidad"], datos["descripcion"], usuario),
        )
        if producto["repuesto_id"] is not None:
            self.con.execute(
                "UPDATE repuestos SET existencia = MAX(0, existencia - ?) WHERE id = ?",
                (datos["cantidad"], producto["repuesto_id"]),
            )
        dano = self._danos("WHERE n.id = ?", (cursor.lastrowid,))[0]
        self.con.execute(
            "UPDATE danos_pedido SET pdf = ? WHERE id = ?",
            (dano_pdf({**pedido, **dano, "pedido": pedido["codigo"], "cantidad_pedida": producto["cantidad"]}), dano["id"]),
        )
        return self.obtener_completo(pedido_id)

    def cancelar(self, pedido_id: int) -> None:
        pedido = self.obtener_por_id(pedido_id)
        if pedido["estado"] != "pedido":
            raise HTTPException(status_code=400, detail="Solo se cancela un pedido que todavía no sale del proveedor")
        if pedido["fecha_pago"]:
            raise HTTPException(status_code=400, detail="Un pedido ya pagado no se cancela")
        self.con.execute("DELETE FROM pedidos WHERE id = ?", (pedido_id,))

    def guardar_pdf(self, pedido_id: int) -> None:
        self.con.execute(
            "UPDATE pedidos SET pdf = ? WHERE id = ?", (pedido_pdf(self.obtener_completo(pedido_id)), pedido_id)
        )

    def pdf(self, pedido_id: int) -> bytes:
        if self.obtener_por_id(pedido_id)["pdf"] is None:
            self.guardar_pdf(pedido_id)
        return self.obtener_por_id(pedido_id)["pdf"]

    def pdf_de_dano(self, dano_id: int) -> bytes:
        fila = self.con.execute("SELECT pdf FROM danos_pedido WHERE id = ?", (dano_id,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=404, detail="Reporte de daño no encontrado")
        return fila["pdf"]

    def correo(self, pedido_id: int, motivo: str, dano_id: int | None = None) -> dict:
        """Mensaje para el proveedor (con el correo del taller en copia), listo para abrir en el correo."""
        p = self.obtener_completo(pedido_id)
        lista = "\n".join(
            f"- {d['producto']} · código {d['codigo']} · tanda {d['tanda'] or '—'} · {d['cantidad']} unidades"
            for d in p["productos"]
        )
        saludo = f"Buen día{', ' + p['contacto'] if p['contacto'] else ''}:"
        if motivo == "pedido":
            asunto = f"Pedido {p['codigo']} · {NOMBRE_TALLER}"
            cuerpo = f"{saludo}\n\nLes hacemos el siguiente pedido:\n{lista}\n\n" + (f"Notas: {p['notas']}\n\n" if p["notas"] else "")
        elif motivo == "recibido":
            if p["estado"] != "recibido":
                raise HTTPException(status_code=400, detail="El pedido todavía no se ha recibido")
            asunto = f"Pedido {p['codigo']} recibido · {NOMBRE_TALLER}"
            cuerpo = (f"{saludo}\n\nLes confirmamos que el pedido {p['codigo']} (factura {p['factura_proveedor'] or '—'}) "
                      f"llegó al taller el {p['fecha_recibido']}.\n\nProductos recibidos:\n{lista}\n\n")
        else:
            dano = next((d for d in p["danos"] if d["id"] == dano_id), None)
            if dano is None:
                raise HTTPException(status_code=404, detail="Reporte de daño no encontrado")
            asunto = f"Producto dañado en el pedido {p['codigo']} · {NOMBRE_TALLER}"
            cuerpo = (f"{saludo}\n\nEn el pedido {p['codigo']} (factura {p['factura_proveedor'] or '—'}) llegó producto dañado:\n"
                      f"- Producto: {dano['producto']}\n- Código: {dano['codigo']}\n- Tanda: {dano['tanda'] or '—'}\n"
                      f"- Cantidad dañada: {dano['cantidad']}\n- Recibido el: {p['fecha_recibido']}\n\n"
                      f"Qué pasó: {dano['descripcion']}\n\nAdjuntamos el reporte {dano['numero']} en PDF.\n\n")
        cuerpo += f"Saludos,\n{NOMBRE_TALLER}"
        copia = correo_del_taller()
        parametros = "&".join(
            f"{clave}={quote(valor)}" for clave, valor in (("cc", copia), ("subject", asunto), ("body", cuerpo)) if valor
        )
        return {
            "para": p["proveedor_correo"], "copia": copia, "asunto": asunto, "cuerpo": cuerpo,
            "enlace": f"mailto:{quote(p['proveedor_correo'] or '')}?{parametros}",
        }


FACTURA_CERRADA = "La factura del proveedor ya está registrada: la tanda y el costo no se pueden cambiar"
ESTADOS_PEDIDO = {"pedido": "Pedido", "en_camino": "En camino", "recibido": "Recibido"}
NOMBRE_ESTADO = {"recibido": "Recibido", "en reparacion": "En reparación", "listo": "Listo", "entregado": "Entregado"}
NOMBRE_TRANSMISION = {"mecanica": "Mecánico (de cambios)", "automatica": "Automático", "semiautomatica": "Semiautomático", "electrica": "Eléctrico", "hibrida": "Híbrido"}


def factura_del_proyecto(con: sqlite3.Connection, orden_id: int) -> bytes:
    """Factura del proyecto en PDF: todo lo que se hizo y se gastó, y lo que se ha pagado."""
    ordenes = RepositorioOrden(con)
    orden = ordenes.obtener_por_id(orden_id)
    vehiculo = RepositorioVehiculo(con).obtener_por_id(orden["vehiculo_id"])
    cliente = RepositorioCliente(con).obtener_por_id(vehiculo["cliente_id"])
    cobro = RepositorioPago(con).cobro(orden_id)
    retraso = ""
    if cobro["meses_retraso"]:
        retraso = f"{cobro['meses_retraso']} {'mes' if cobro['meses_retraso'] == 1 else 'meses'} de retraso en el pago"
    return factura_pdf({
        **orden,
        "numero": f"FAC-{orden_id:06d}",
        "estado": NOMBRE_ESTADO[orden["estado"]],
        "calificacion": NOMBRE_CALIFICACION.get(orden["calificacion"]) if orden["calificacion"] else None,
        "cliente": cliente["nombre"], "telefono": cliente["telefono"],
        "placa": vehiculo["placa"], "marca": vehiculo["marca"], "modelo": vehiculo["modelo"], "anio": vehiculo["anio"],
        "escala": NOMBRE_CATEGORIA[vehiculo["categoria"]], "transmision": NOMBRE_TRANSMISION[vehiculo["transmision"]],
        "equipo": ordenes.equipo_detallado(orden_id),
        "novedades": RepositorioNotificacion(con).de_orden(orden_id),
        "repuestos": RepositorioDetalle(con).obtener_de_orden(orden_id),
        "total": cobro["total"], "pagado": cobro["pagado"], "saldo": cobro["saldo"],
        "pagos": cobro["pagos"], "retraso": retraso,
    })


MESES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")
TIPOS_COBRO = {"pago": "Pago", "anticipo": "Anticipo", "venta": "Venta"}


def hoja_de_cobros(cobros: list[dict]) -> bytes:
    """Los cobros en una hoja de Excel, con la nota del sistema."""
    return hoja_xlsx(
        "Cobros",
        ["Factura", "Fecha", "Tipo", "Concepto", "Pagó", "Identidad", "Forma de pago", "Monto (L)", "Registró", "Nota del sistema"],
        [[c["numero"], c["fecha"], TIPOS_COBRO[c["tipo"]], c["concepto"], c["pagador"], c["identidad"], c["metodo"], c["monto"],
          c["registrado_por"], c["nota"]] for c in cobros],
    )


class RepositorioArchivoCobros:
    """Archivo de cobros. Un período es un mes («2026-11») o un año («2026»): al terminar se guarda con
    sus totales, su PDF y su Excel. El que está en curso se arma en el momento."""

    COLUMNAS = ("periodo", "cobros", "total", "efectivo", "tarjeta", "transferencia", "archivado_en")

    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def archivar(self) -> None:
        """Guarda los meses y los años que ya terminaron. Si un cobro archivado se anuló, rehace su mes y su año."""
        hoy = date.today().isoformat()
        periodos: dict[str, list[dict]] = {}
        for cobro in RepositorioPago(self.con).comprobantes():
            for periodo in (cobro["fecha"][:7], cobro["fecha"][:4]):
                if periodo < hoy[:len(periodo)]:
                    periodos.setdefault(periodo, []).append(cobro)
        guardados = {p["periodo"]: (p["cobros"], p["total"]) for p in self._guardados()}
        for periodo in guardados.keys() - periodos.keys():
            self.con.execute("DELETE FROM archivo_cobros WHERE periodo = ?", (periodo,))
        for periodo, cobros in periodos.items():
            resumen = self._resumen(cobros)
            if guardados.get(periodo) == (resumen["cobros"], resumen["total"]):
                continue
            self.con.execute(
                "INSERT OR REPLACE INTO archivo_cobros (periodo, cobros, total, efectivo, tarjeta, transferencia, pdf, excel) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (periodo, *resumen.values(), self._pdf(periodo, cobros), hoja_de_cobros(cobros)),
            )

    def listar(self) -> list[dict]:
        self.archivar()
        return self._guardados()

    def documento(self, periodo: str, formato: str) -> bytes:
        """El PDF o el Excel de un período: el guardado si ya terminó, o uno al momento si sigue en curso."""
        self.archivar()
        columna = {"pdf": "pdf", "xlsx": "excel"}[formato]
        fila = self.con.execute(f"SELECT {columna} FROM archivo_cobros WHERE periodo = ?", (periodo,)).fetchone()
        if fila:
            return fila[0]
        cobros = [c for c in RepositorioPago(self.con).comprobantes() if c["fecha"].startswith(periodo)]
        if not cobros:
            raise HTTPException(status_code=404, detail="No hay cobros en ese período")
        return self._pdf(periodo, cobros) if formato == "pdf" else hoja_de_cobros(cobros)

    def _guardados(self) -> list[dict]:
        filas = self.con.execute(f"SELECT {', '.join(self.COLUMNAS)} FROM archivo_cobros ORDER BY periodo DESC")
        return [dict(fila) for fila in filas]

    @staticmethod
    def _resumen(cobros: list[dict]) -> dict:
        def suma(metodo: str | None = None) -> float:
            return round(sum(c["monto"] for c in cobros if metodo in (None, c["metodo"])), 2)

        return {"cobros": len(cobros), "total": suma(), **{metodo: suma(metodo) for metodo in METODOS}}

    def _pdf(self, periodo: str, cobros: list[dict]) -> bytes:
        meses = []
        if len(periodo) == 4:
            titulo = periodo
            for numero, nombre in enumerate(MESES, start=1):
                del_mes = [c for c in cobros if c["fecha"].startswith(f"{periodo}-{numero:02d}")]
                meses.append([nombre, str(len(del_mes)), dinero(sum(c["monto"] for c in del_mes))])
        else:
            titulo = f"{MESES[int(periodo[5:]) - 1]} {periodo[:4]}"
        filas = [[c["numero"], c["fecha"][:16], c["concepto"], c["pagador"], METODOS[c["metodo"]], dinero(c["monto"])]
                 for c in reversed(cobros)]
        return cobros_pdf(titulo, self._resumen(cobros), meses, filas)


class RepositorioCaja(RepositorioBase):
    """Cierre de caja: al final del día se cuadra lo cobrado con el efectivo contado."""

    tabla = "cierres_caja"
    no_encontrado = "Cierre de caja no encontrado"
    COLUMNAS = ("id", "fecha", "cobros", "total", "efectivo", "tarjeta", "transferencia", "efectivo_contado",
                "diferencia", "notas", "cerrado_por", "cerrado_en")

    def del_dia(self, fecha: str) -> dict | None:
        fila = self.con.execute(f"SELECT {', '.join(self.COLUMNAS)} FROM cierres_caja WHERE fecha = ?", (fecha,)).fetchone()
        return dict(fila) if fila else None

    def exigir_abierta(self) -> None:
        if self.del_dia(date.today().isoformat()):
            raise HTTPException(
                status_code=400, detail="La caja de hoy ya se cerró: la administración puede reabrirla para registrar más cobros"
            )

    def resumen(self, fecha: str) -> dict:
        detalle = [c for c in RepositorioPago(self.con).comprobantes() if c["fecha"].startswith(fecha)]
        detalle.sort(key=lambda c: c["fecha"])
        por_metodo = {m: round(sum(c["monto"] for c in detalle if c["metodo"] == m), 2) for m in ("efectivo", "tarjeta", "transferencia")}
        cierre = self.del_dia(fecha)
        return {
            "fecha": fecha, "cerrada": cierre is not None, "cierre": cierre, "cobros": len(detalle),
            "total": round(sum(c["monto"] for c in detalle), 2), **por_metodo, "detalle": detalle,
        }

    def cerrar(self, fecha: str, efectivo_contado: float, notas: str | None, usuario: str) -> dict:
        if fecha > date.today().isoformat():
            raise HTTPException(status_code=400, detail="No se puede cerrar un día que todavía no llega")
        if self.del_dia(fecha):
            raise HTTPException(status_code=409, detail="La caja de ese día ya se cerró")
        r = self.resumen(fecha)
        diferencia = round(efectivo_contado - r["efectivo"], 2)
        cursor = self.con.execute(
            """
            INSERT INTO cierres_caja (fecha, cobros, total, efectivo, tarjeta, transferencia, efectivo_contado, diferencia, notas, cerrado_por)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (fecha, r["cobros"], r["total"], r["efectivo"], r["tarjeta"], r["transferencia"], round(efectivo_contado, 2),
             diferencia, notas, usuario),
        )
        cierre = self.del_dia(fecha)
        self.con.execute("UPDATE cierres_caja SET pdf = ? WHERE id = ?", (cierre_pdf({**cierre, "detalle": r["detalle"]}), cursor.lastrowid))
        return cierre

    def listar(self) -> list[dict]:
        filas = self.con.execute(f"SELECT {', '.join(self.COLUMNAS)} FROM cierres_caja ORDER BY fecha DESC").fetchall()
        return [dict(f) for f in filas]

    def pdf(self, cierre_id: int) -> bytes:
        return self.obtener_por_id(cierre_id)["pdf"]

    def reabrir(self, cierre_id: int) -> None:
        self.eliminar(cierre_id)


class RepositorioAvisoAuxiliar(RepositorioBase):
    """Reportes y avisos que los ayudantes mandan a la administración."""

    tabla = "avisos_auxiliar"
    columnas = ("usuario_id", "autor", "tipo", "titulo", "descripcion", "tarea_id", "pedido_id")
    no_encontrado = "Aviso no encontrado"

    def enviar(self, usuario: dict, datos: dict) -> dict:
        if datos.get("tarea_id") is not None:
            RepositorioTarea(self.con)._visible(datos["tarea_id"], usuario["id"])
        if datos.get("pedido_id") is not None:
            RepositorioPedido(self.con).obtener_por_id(datos["pedido_id"])
        return self.crear({**datos, "usuario_id": usuario["id"], "autor": usuario["nombre"] or usuario["username"]})

    def listar(self, usuario_id: int | None = None) -> list[dict]:
        donde, valores = (" WHERE usuario_id = ?", [usuario_id]) if usuario_id else ("", [])
        filas = self.con.execute(f"SELECT * FROM avisos_auxiliar{donde} ORDER BY id DESC", valores).fetchall()
        return [dict(f) for f in filas]

    def marcar_visto(self, aviso_id: int) -> dict:
        self.obtener_por_id(aviso_id)
        self.con.execute("UPDATE avisos_auxiliar SET estado = 'visto' WHERE id = ?", (aviso_id,))
        return self.obtener_por_id(aviso_id)


class RepositorioMensajeAuxiliar(RepositorioBase):
    """Mensajería entre recepción y los ayudantes, igual que la de los mecánicos."""

    tabla = "mensajes_auxiliar"
    columnas = ("usuario_id", "remitente", "direccion", "asunto", "texto", "tarea_id")
    no_encontrado = "Mensaje no encontrado"
    CONSULTA = "SELECT x.*, COALESCE(u.nombre, u.username) AS auxiliar FROM mensajes_auxiliar x JOIN usuarios u ON u.id = x.usuario_id"

    def enviar(self, usuario_ids: list[int], datos: dict, remitente: str) -> list[dict]:
        enviados = []
        for usuario_id in dict.fromkeys(usuario_ids):
            if not self.con.execute("SELECT 1 FROM usuarios WHERE id = ? AND rol = 'auxiliar'", (usuario_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Ayudante no encontrado")
            mensaje = self.crear({**datos, "usuario_id": usuario_id, "remitente": remitente, "direccion": "a_auxiliar"})
            enviados.append(self.obtener_completo(mensaje["id"]))
        return enviados

    def escribir_a_recepcion(self, usuario: dict, datos: dict) -> dict:
        if datos.get("tarea_id") is not None:
            RepositorioTarea(self.con)._visible(datos["tarea_id"], usuario["id"])
        mensaje = self.crear({**datos, "usuario_id": usuario["id"], "remitente": usuario["nombre"] or usuario["username"],
                              "direccion": "a_recepcion"})
        return self.obtener_completo(mensaje["id"])

    def listar(self, usuario_id: int | None = None) -> list[dict]:
        donde, valores = (" WHERE x.usuario_id = ?", [usuario_id]) if usuario_id else ("", [])
        return [dict(f) for f in self.con.execute(self.CONSULTA + donde + " ORDER BY x.id DESC", valores).fetchall()]

    def obtener_completo(self, mensaje_id: int) -> dict:
        self.obtener_por_id(mensaje_id)
        return dict(self.con.execute(self.CONSULTA + " WHERE x.id = ?", (mensaje_id,)).fetchone())

    def marcar_leido(self, mensaje_id: int, usuario_id: int) -> None:
        mensaje = self.obtener_por_id(mensaje_id)
        if mensaje["usuario_id"] != usuario_id or mensaje["direccion"] != "a_auxiliar":
            raise HTTPException(status_code=404, detail=self.no_encontrado)
        self.con.execute("UPDATE mensajes_auxiliar SET leido = 1 WHERE id = ?", (mensaje_id,))

    def marcar_todos(self, usuario_id: int) -> int:
        return self.con.execute(
            "UPDATE mensajes_auxiliar SET leido = 1 WHERE usuario_id = ? AND direccion = 'a_auxiliar' AND leido = 0", (usuario_id,)
        ).rowcount

    def marcar_leido_por_recepcion(self, mensaje_id: int) -> None:
        mensaje = self.obtener_por_id(mensaje_id)
        if mensaje["direccion"] != "a_recepcion":
            raise HTTPException(status_code=400, detail="Ese mensaje lo envió recepción")
        self.con.execute("UPDATE mensajes_auxiliar SET leido = 1 WHERE id = ?", (mensaje_id,))
