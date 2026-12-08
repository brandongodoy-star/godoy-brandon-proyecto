"""Genera las copias en PDF de los reportes sin librerías externas.

Escribe un PDF 1.4 sencillo a mano: páginas tamaño carta, fuentes Helvetica (que todo lector de PDF
trae incluidas) y texto en WinAnsi, que cubre las tildes y la ñ del español.
"""

import os
import re
from datetime import datetime

from configuracion import CARPETA, NOMBRE_TALLER

ANCHO, ALTO = 612, 792  # carta, en puntos
MARGEN = 56
NARANJA = (0.91, 0.35, 0.05)
GRIS = (0.42, 0.45, 0.49)
NEGRO = (0.11, 0.13, 0.14)

# El mismo dibujo que usa la página: solo tiene M, L, C y Z, que en PDF son m, l, c y h
with open(os.path.join(CARPETA, "frontend", "logo.svg"), encoding="utf-8") as _archivo:
    LOGO = re.search(r'id="marca"[^>]* d="([^"]+)"', _archivo.read()).group(1)

TIPOS_REPORTE = {
    "equipo": "Falla de equipo o herramienta",
    "repuestos": "Faltan repuestos",
    "seguridad": "Seguridad",
    "otro": "Otro",
    "desempeno": "Desempeño de un miembro del equipo (reporte del líder)",
}


def _texto_pdf(texto: str) -> str:
    """Pasa el texto a WinAnsi (cp1252) y escapa los caracteres especiales de PDF."""
    crudo = str(texto).encode("cp1252", errors="replace").decode("latin-1")
    return crudo.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _partir(texto: str, tamano: float, ancho: float) -> list[str]:
    """Corta el texto en renglones que caben en `ancho` (aproximando el ancho de Helvetica)."""
    maximo = max(10, int(ancho / (tamano * 0.5)))
    renglones = []
    for parrafo in str(texto).splitlines() or [""]:
        actual = ""
        for palabra in parrafo.split(" "):
            while len(palabra) > maximo:  # palabras larguísimas se cortan
                if actual:
                    renglones.append(actual)
                    actual = ""
                renglones.append(palabra[:maximo])
                palabra = palabra[maximo:]
            prueba = f"{actual} {palabra}".strip()
            if len(prueba) > maximo:
                renglones.append(actual)
                actual = palabra
            else:
                actual = prueba
        renglones.append(actual)
    return renglones


class _Documento:
    """Va dibujando páginas; cuando no cabe más, abre una nueva."""

    def __init__(self, pie: str):
        self.pie = pie
        self.paginas: list[list[str]] = []
        self.nueva_pagina()

    def nueva_pagina(self) -> None:
        self.ops: list[str] = []
        self.paginas.append(self.ops)
        self.y = ALTO - MARGEN

    def texto(self, x: float, y: float, contenido: str, tamano: float = 11, negrita: bool = False, color=NEGRO) -> None:
        fuente = "F2" if negrita else "F1"
        self.ops.append(
            f"{color[0]} {color[1]} {color[2]} rg BT /{fuente} {tamano} Tf {x:.1f} {y:.1f} Td ({_texto_pdf(contenido)}) Tj ET"
        )

    def rectangulo(self, x: float, y: float, ancho: float, alto: float, color) -> None:
        self.ops.append(f"{color[0]} {color[1]} {color[2]} rg {x:.1f} {y:.1f} {ancho:.1f} {alto:.1f} re f")

    def membrete(self, subtitulo: str) -> None:
        """Banda de color con el logo (una tuerca en forma de G) y el nombre del taller."""
        self.rectangulo(0, ALTO - 88, ANCHO, 88, NARANJA)
        trazos = " ".join(f"{numeros} {orden.lower().replace('z', 'h')}" for orden, numeros in re.findall(r"([MLCZ])([^MLCZ]*)", LOGO))
        self.ops.append(f"q 1 1 1 rg 0.6375 0 0 -0.6375 {MARGEN - 6} {ALTO - 31} cm {trazos} f* Q")
        self.texto(MARGEN + 44, ALTO - 46, NOMBRE_TALLER, 20, negrita=True, color=(1, 1, 1))
        self.texto(MARGEN + 44, ALTO - 66, subtitulo, 10.5, color=(1, 0.93, 0.88))

    def linea(self, y: float) -> None:
        self.ops.append(f"0.85 0.84 0.81 RG 0.8 w {MARGEN} {y:.1f} m {ANCHO - MARGEN} {y:.1f} l S")

    def espacio(self, alto: float) -> None:
        """Asegura que quepan `alto` puntos más; si no, sigue en otra página."""
        if self.y - alto < MARGEN + 30:
            self.nueva_pagina()

    def parrafo(self, contenido: str, tamano: float = 11, sangria: float = 0) -> None:
        for renglon in _partir(contenido, tamano, ANCHO - 2 * MARGEN - sangria):
            self.espacio(tamano + 6)
            self.texto(MARGEN + sangria, self.y, renglon, tamano)
            self.y -= tamano + 5

    def tabla(self, columnas: list[tuple[str, float]], filas: list[list[str]], tamano: float = 9.5) -> None:
        """Tabla con encabezado gris; cada celda se parte en renglones según el ancho de su columna."""
        ancho_total = ANCHO - 2 * MARGEN

        def encabezado() -> None:
            self.rectangulo(MARGEN, self.y - 6, ancho_total, 20, (0.95, 0.94, 0.92))
            x = MARGEN + 6
            for titulo, ancho in columnas:
                self.texto(x, self.y, titulo.upper(), 8, negrita=True, color=GRIS)
                x += ancho
            self.y -= 22

        self.espacio(40)
        encabezado()
        for fila in filas:
            partes = [_partir(valor, tamano, ancho - 10) for valor, (_, ancho) in zip(fila, columnas)]
            alto = max(len(p) for p in partes) * (tamano + 3) + 8
            if self.y - alto < MARGEN + 30:
                self.nueva_pagina()
                encabezado()
            x = MARGEN + 6
            for renglones, (_, ancho) in zip(partes, columnas):
                for i, renglon in enumerate(renglones):
                    self.texto(x, self.y - i * (tamano + 3), renglon, tamano)
                x += ancho
            self.y -= alto
            self.ops.append(f"0.9 0.89 0.86 RG 0.5 w {MARGEN} {self.y + tamano + 2:.1f} m {ANCHO - MARGEN} {self.y + tamano + 2:.1f} l S")
        self.y -= 6

    def bytes(self) -> bytes:
        total = len(self.paginas)
        objetos = [
            "<< /Type /Catalog /Pages 2 0 R >>",
            None,  # páginas: se completa abajo
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        ]
        hijos = []
        for numero, ops in enumerate(self.paginas, start=1):
            pie = [
                f"{GRIS[0]} {GRIS[1]} {GRIS[2]} rg BT /F1 8.5 Tf {MARGEN} 30 Td ({_texto_pdf(self.pie)}) Tj ET",
                f"{GRIS[0]} {GRIS[1]} {GRIS[2]} rg BT /F1 8.5 Tf {ANCHO - MARGEN - 60} 30 Td "
                f"({_texto_pdf(f'Página {numero} de {total}')}) Tj ET",
            ]
            contenido = "\n".join(ops + pie).encode("latin-1")
            objetos.append(f"<< /Length {len(contenido)} >>\nstream\n".encode("latin-1") + contenido + b"\nendstream")
            contenido_id = len(objetos)
            objetos.append(
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ANCHO} {ALTO}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {contenido_id} 0 R >>"
            )
            hijos.append(f"{len(objetos)} 0 R")
        objetos[1] = f"<< /Type /Pages /Kids [{' '.join(hijos)}] /Count {total} >>"

        salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        posiciones = []
        for numero, objeto in enumerate(objetos, start=1):
            posiciones.append(len(salida))
            cuerpo = objeto if isinstance(objeto, bytes) else objeto.encode("latin-1")
            salida += f"{numero} 0 obj\n".encode() + cuerpo + b"\nendobj\n"
        inicio_xref = len(salida)
        salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
        for posicion in posiciones:
            salida += f"{posicion:010d} 00000 n \n".encode()
        salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n".encode()
        return bytes(salida)


def reporte_pdf(reporte: dict) -> bytes:
    """Copia en PDF de un reporte tal como se envió: datos, a quién se refiere y su descripción."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Copia del reporte #{reporte['id']} generada el {generado}")

    doc.membrete("Copia oficial de un reporte enviado a recepción")
    doc.texto(ANCHO - MARGEN - 110, ALTO - 50, f"Reporte #{reporte['id']}", 15, negrita=True, color=(1, 1, 1))
    doc.y = ALTO - 128

    for renglon in _partir(reporte["titulo"], 17, ANCHO - 2 * MARGEN):
        doc.texto(MARGEN, doc.y, renglon, 17, negrita=True)
        doc.y -= 22
    doc.y -= 4
    doc.linea(doc.y)
    doc.y -= 24

    datos = [
        ("Tipo", TIPOS_REPORTE.get(reporte["tipo"], reporte["tipo"])),
        ("Enviado por", reporte.get("mecanico") or "—"),
        ("Fecha de envío", reporte.get("fecha") or "—"),
        ("Proyecto", f"#{reporte['orden_id']}" + (f" · {reporte['placa']}" if reporte.get("placa") else "")
         if reporte.get("orden_id") else "Sin proyecto"),
    ]
    if reporte.get("sobre_mecanico"):
        datos.append(("Sobre el mecánico", reporte["sobre_mecanico"]))
    datos.append(("Estado al enviarlo", "Abierto: pendiente de que recepción lo resuelva"))
    for etiqueta, valor in datos:
        doc.espacio(20)
        doc.texto(MARGEN, doc.y, etiqueta.upper(), 8.5, negrita=True, color=GRIS)
        renglones = _partir(valor, 11, ANCHO - 2 * MARGEN - 150)
        for i, renglon in enumerate(renglones):
            doc.texto(MARGEN + 150, doc.y - i * 15, renglon, 11)
        doc.y -= 15 * len(renglones) + 6

    doc.y -= 8
    doc.espacio(40)
    doc.linea(doc.y)
    doc.y -= 26
    doc.texto(MARGEN, doc.y, "DESCRIPCIÓN", 8.5, negrita=True, color=GRIS)
    doc.y -= 20
    doc.parrafo(reporte["descripcion"], 11.5)
    return doc.bytes()


def _dinero(valor: float) -> str:
    return f"L {valor:,.2f}"


def comprobante_pdf(c: dict) -> bytes:
    """Factura en PDF de un pago, un anticipo o una venta de repuesto.

    `c` trae: tipo («pago», «anticipo» o «venta»), numero, fecha, los datos de quien pagó,
    concepto (lista de (etiqueta, valor)), detalle (filas de concepto, cantidad, precio y subtotal),
    forma de pago, monto, totales del proyecto si los hay y quién lo registró.
    """
    titulos = {"pago": "Factura de pago", "anticipo": "Factura de pago anticipado", "venta": "Factura de venta"}
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · {titulos[c['tipo']]} {c['numero']} generada el {generado}")

    doc.membrete(titulos[c["tipo"]])
    doc.texto(ANCHO - MARGEN - 120, ALTO - 50, c["numero"], 15, negrita=True, color=(1, 1, 1))
    doc.y = ALTO - 122

    # Monto destacado
    doc.rectangulo(MARGEN, doc.y - 46, ANCHO - 2 * MARGEN, 52, (0.99, 0.94, 0.90))
    doc.texto(MARGEN + 16, doc.y - 14, "MONTO RECIBIDO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 16, doc.y - 36, _dinero(c["monto"]), 20, negrita=True, color=NARANJA)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 14, "FECHA", 8.5, negrita=True, color=GRIS)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 32, c["fecha"], 11.5)
    doc.y -= 74

    def seccion(titulo: str, filas: list[tuple[str, str]]) -> None:
        doc.espacio(40)
        doc.texto(MARGEN, doc.y, titulo, 12, negrita=True)
        doc.y -= 8
        doc.linea(doc.y)
        doc.y -= 18
        for etiqueta, valor in filas:
            renglones = _partir(valor, 11, ANCHO - 2 * MARGEN - 160)
            doc.espacio(15 * len(renglones) + 2)
            doc.texto(MARGEN, doc.y, etiqueta.upper(), 8.5, negrita=True, color=GRIS)
            for i, renglon in enumerate(renglones):
                doc.texto(MARGEN + 160, doc.y - i * 15, renglon, 11)
            doc.y -= 15 * len(renglones) + 2
        doc.y -= 10

    pagador = [("Nombre", c["pagador"]), ("Identidad", c.get("identidad") or "—")]
    if c.get("correo"):
        pagador.append(("Correo", c["correo"]))
    seccion("Datos de quien paga", pagador)
    seccion("Concepto", [*c["concepto"], ("Registrado por", c.get("registrado_por") or "—")])
    if c.get("detalle"):
        doc.espacio(60)
        doc.texto(MARGEN, doc.y, "Detalle", 12, negrita=True)
        doc.y -= 22
        doc.tabla([("Concepto", 230), ("Cantidad", 70), ("Precio", 100), ("Subtotal", 100)], c["detalle"])
        doc.y -= 10
    seccion("Forma de pago", c["forma"])
    if c.get("totales"):
        seccion("Estado de la cuenta", c["totales"])

    doc.espacio(14)
    doc.parrafo("Documento interno del taller: no sustituye a la factura fiscal autorizada por el SAR.", 9)
    return doc.bytes()


def _encabezado(doc: _Documento, subtitulo: str, numero: str) -> None:
    doc.membrete(subtitulo)
    doc.texto(ANCHO - MARGEN - 120, ALTO - 50, numero, 15, negrita=True, color=(1, 1, 1))
    doc.y = ALTO - 122


def _seccion(doc: _Documento, titulo: str, filas: list[tuple[str, str]]) -> None:
    doc.espacio(40)
    doc.texto(MARGEN, doc.y, titulo, 12, negrita=True)
    doc.y -= 8
    doc.linea(doc.y)
    doc.y -= 18
    for etiqueta, valor in filas:
        renglones = _partir(valor, 11, ANCHO - 2 * MARGEN - 160)
        doc.espacio(15 * len(renglones) + 6)
        doc.texto(MARGEN, doc.y, etiqueta.upper(), 8.5, negrita=True, color=GRIS)
        for i, renglon in enumerate(renglones):
            doc.texto(MARGEN + 160, doc.y - i * 15, renglon, 11)
        doc.y -= 15 * len(renglones) + 6
    doc.y -= 10


ESTADOS_PEDIDO = {"pedido": "Pedido al proveedor", "en_camino": "En camino al taller", "recibido": "Recibido en el taller"}


def pedido_pdf(p: dict) -> bytes:
    """«Factura» o comprobante del pedido: proveedor, productos con código y tanda, y los datos del envío."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Pedido {p['codigo']} generado el {generado}")
    _encabezado(doc, "Comprobante de pedido a proveedor", p["codigo"])

    doc.rectangulo(MARGEN, doc.y - 46, ANCHO - 2 * MARGEN, 52, (0.99, 0.94, 0.90))
    doc.texto(MARGEN + 16, doc.y - 14, "ESTADO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 16, doc.y - 34, ESTADOS_PEDIDO[p["estado"]], 15, negrita=True, color=NARANJA)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 14, "FECHA DEL PEDIDO", 8.5, negrita=True, color=GRIS)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 32, p["fecha"], 11.5)
    doc.y -= 74

    _seccion(doc, "Proveedor", [
        ("Nombre", p["proveedor"]), ("Contacto", p.get("contacto") or "—"),
        ("Correo", p.get("proveedor_correo") or p.get("correo") or "—"), ("Teléfono", p.get("telefono") or "—"),
    ])
    doc.espacio(40)
    doc.texto(MARGEN, doc.y, "Productos", 12, negrita=True)
    if not p.get("factura_en"):
        doc.texto(MARGEN + 80, doc.y, "La tanda y el costo de los productos nuevos llegan en la factura del proveedor", 9, color=GRIS)
    doc.y -= 22
    _tabla_productos(doc, p)


    _seccion(doc, "Envío", [
        ("Factura o guía", p.get("factura_proveedor") or "—"),
        ("Salió del proveedor", p.get("fecha_envio") or "—"),
        ("Llegada estimada", p.get("fecha_estimada") or "—"),
    ])
    registro = [
        ("Pedido por", p.get("creado_por_nombre") or p.get("creado_por") or "—"),
        ("Recibido por", p.get("recibido_por") or "—"),
        ("Fecha de recibido", p.get("fecha_recibido") or "—"),
        ("Pago", f"{p['fecha_pago']} · {PAGO_EMPRESA} · {p.get('pagado_por_nombre') or p.get('pagado_por')}"
         if p.get("fecha_pago") else "Pendiente"),
    ]
    if p.get("notas"):
        registro.append(("Notas", p["notas"]))
    _seccion(doc, "Registro", registro)
    return doc.bytes()


# Las compras a proveedores se pagan directo con el dinero de la empresa
PAGO_EMPRESA = "Dinero de la empresa"
NOMBRE_ROL = {"administrador": "Administración", "recepcion": "Recepción"}


def _tabla_productos(doc: _Documento, p: dict) -> None:
    """Producto por producto con su tanda, costo y total; abajo, el total a pagar de todo el pedido."""
    filas = [[d["producto"], d["codigo"], d.get("tanda") or "—", str(d["cantidad"]),
              _dinero(d["costo_unitario"]) if d.get("costo_unitario") else "—",
              _dinero(d["costo_unitario"] * d["cantidad"]) if d.get("costo_unitario") else "—"] for d in p["productos"]]
    doc.tabla([("Producto", 150), ("Código", 80), ("Tanda", 70), ("Cantidad", 55), ("Costo unit.", 72), ("Total", 73)], filas)
    doc.espacio(40)
    doc.rectangulo(ANCHO - MARGEN - 230, doc.y - 12, 230, 30, (0.99, 0.94, 0.90))
    doc.texto(ANCHO - MARGEN - 220, doc.y, "TOTAL A PAGAR", 8.5, negrita=True, color=GRIS)
    total = sum(d["costo_unitario"] * d["cantidad"] for d in p["productos"] if d.get("costo_unitario"))
    doc.texto(ANCHO - MARGEN - 120, doc.y - 2, _dinero(total) if p.get("factura_en") else f"{_dinero(total)} + factura" if total else "Pendiente", 13 if p.get("factura_en") else 11, negrita=True, color=NARANJA)
    doc.y -= 40


def pago_pedido_pdf(p: dict) -> bytes:
    """Comprobante del pago al proveedor: lo comprado, el total pagado y la firma de quien hizo el pedido."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Comprobante de pago {p['numero']} generado el {generado}")
    _encabezado(doc, "Comprobante de pago a proveedor", p["numero"])

    doc.rectangulo(MARGEN, doc.y - 46, ANCHO - 2 * MARGEN, 52, (0.99, 0.94, 0.90))
    doc.texto(MARGEN + 16, doc.y - 14, "TOTAL PAGADO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 16, doc.y - 36, _dinero(p["total"]), 20, negrita=True, color=NARANJA)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 14, "FECHA DEL PAGO", 8.5, negrita=True, color=GRIS)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 32, p["fecha_pago"], 11.5)
    doc.y -= 74

    _seccion(doc, "Pago", [
        ("Proveedor", p["proveedor"]),
        ("Pedido", p["codigo"]),
        ("Factura del proveedor", p.get("factura_proveedor") or "—"),
        ("Pagado con", PAGO_EMPRESA),
        ("Registró el pago", p.get("pagado_por_nombre") or p.get("pagado_por") or "—"),
    ])
    doc.espacio(40)
    doc.texto(MARGEN, doc.y, "Productos comprados", 12, negrita=True)
    doc.y -= 22
    _tabla_productos(doc, p)

    # Firma: la de quien hizo el pedido (su nombre sale de su cuenta)
    doc.espacio(110)
    doc.y -= 50
    x = (ANCHO - 240) / 2
    doc.ops.append(f"0.2 0.2 0.2 RG 0.8 w {x:.1f} {doc.y:.1f} m {x + 240:.1f} {doc.y:.1f} l S")
    nombre = p.get("creado_por_nombre") or p.get("creado_por") or "—"
    doc.texto(x, doc.y - 16, nombre, 11, negrita=True)
    doc.texto(x, doc.y - 30, f"{NOMBRE_ROL.get(p.get('creado_por_rol'), 'Personal del taller')} · hizo el pedido", 9, color=GRIS)
    doc.y -= 56
    doc.parrafo("Documento interno del taller: no sustituye a la factura fiscal del proveedor.", 9)
    return doc.bytes()


def dano_pdf(d: dict) -> bytes:
    """Reporte al proveedor de un producto que llegó dañado, con su código y su tanda."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Reporte de daño {d['numero']} generado el {generado}")
    _encabezado(doc, "Reporte de producto dañado al proveedor", d["numero"])
    _seccion(doc, "Producto dañado", [
        ("Producto", d["producto"]), ("Código", d["codigo"]), ("Tanda", d.get("tanda") or "—"),
        ("Cantidad dañada", f"{d['cantidad']} de {d['cantidad_pedida']}"),
    ])
    _seccion(doc, "Pedido", [
        ("Pedido", d["pedido"]), ("Proveedor", d["proveedor"]), ("Factura o guía", d.get("factura_proveedor") or "—"),
        ("Recibido el", d.get("fecha_recibido") or "—"),
    ])
    doc.espacio(40)
    doc.texto(MARGEN, doc.y, "Qué pasó", 12, negrita=True)
    doc.y -= 8
    doc.linea(doc.y)
    doc.y -= 20
    doc.parrafo(d["descripcion"], 11.5)
    doc.y -= 10
    _seccion(doc, "Registro", [("Reportado por", d.get("reportado_por") or "—"), ("Fecha", d["fecha"])])
    return doc.bytes()


def listado_pdf(titulo: str, subtitulo: str, columnas: list[tuple[str, float]], filas: list[list[str]]) -> bytes:
    """Listado en tabla (por ejemplo, todos los reportes) para archivar o imprimir."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · {titulo} generado el {generado}")
    _encabezado(doc, subtitulo, f"{len(filas)} registros")
    doc.texto(MARGEN, doc.y, titulo, 17, negrita=True)
    doc.y -= 26
    doc.tabla(columnas, filas, tamano=8.5)
    return doc.bytes()



def factura_pdf(f: dict) -> bytes:
    """Factura del proyecto: todo lo que se hizo y se gastó (diagnóstico, equipo, repuestos,
    mano de obra) y lo que se ha pagado."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Factura {f['numero']} generada el {generado}")
    _encabezado(doc, "Factura y detalle del proyecto", f["numero"])

    doc.rectangulo(MARGEN, doc.y - 46, ANCHO - 2 * MARGEN, 52, (0.99, 0.94, 0.90))
    doc.texto(MARGEN + 16, doc.y - 14, "TOTAL DEL PROYECTO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 16, doc.y - 36, _dinero(f["total"]), 20, negrita=True, color=NARANJA)
    doc.texto(MARGEN + 210, doc.y - 14, "PAGADO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 210, doc.y - 34, _dinero(f["pagado"]), 14, negrita=True)
    doc.texto(MARGEN + 350, doc.y - 14, "SALDO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 350, doc.y - 34, _dinero(f["saldo"]), 14, negrita=True, color=NARANJA if f["saldo"] > 0 else NEGRO)
    doc.y -= 74

    _seccion(doc, "Cliente y vehículo", [
        ("Cliente", f"{f['cliente']} · {f['telefono']}"),
        ("Vehículo", f"{f['placa']} · {f['marca']} {f['modelo']} {f['anio']}"),
        ("Gama y clase de auto", f"{f['escala']} · {f['transmision']}"),
    ])
    _seccion(doc, "El trabajo", [
        ("Proyecto", f"#{f['id']} · {f['estado']}"),
        ("Ingresó", f["fecha_ingreso"]),
        ("Fecha límite", f.get("fecha_limite") or "El cliente no especificó"),
        ("Quedó listo", f.get("fecha_listo") or "Todavía no"),
        ("Diagnóstico", f.get("diagnostico") or "Sin diagnóstico"),
        ("Indicaciones del cliente", f.get("indicaciones") or "—"),
        ("Calificación", f.get("calificacion") or "Sin calificar"),
    ])
    doc.espacio(40)
    doc.texto(MARGEN, doc.y, "Equipo que lo reparó", 12, negrita=True)
    doc.y -= 22
    doc.tabla([("Mecánico", 170), ("Papel", 80), ("Tarea", 250)],
              [[m["nombre"], "Líder" if m["es_lider"] else "Acompañante", m.get("tarea") or "—"] for m in f["equipo"]])
    if f["novedades"]:
        doc.espacio(40)
        doc.texto(MARGEN, doc.y, "Lo que se hizo y los problemas que surgieron", 12, negrita=True)
        doc.y -= 22
        doc.tabla([("Fecha", 110), ("Quién", 120), ("Nota", 270)], [[n["fecha"], n.get("mecanico") or "—", n["mensaje"]] for n in f["novedades"]])
    doc.espacio(40)
    doc.texto(MARGEN, doc.y, "Repuestos y mano de obra", 12, negrita=True)
    doc.y -= 22
    filas = [[r["repuesto"], str(r["cantidad"]), _dinero(r["precio"]), _dinero(r["subtotal"])] for r in f["repuestos"]]
    filas.append(["Mano de obra", "—", "—", _dinero(f["mano_obra"])])
    doc.tabla([("Concepto", 230), ("Cantidad", 70), ("Precio", 100), ("Subtotal", 100)], filas)
    doc.texto(ANCHO - MARGEN - 170, doc.y, f"Total: {_dinero(f['total'])}", 11.5, negrita=True)
    doc.y -= 26
    doc.espacio(40)
    doc.texto(MARGEN, doc.y, "Pagos", 12, negrita=True)
    doc.y -= 22
    if f["pagos"]:
        doc.tabla([("Fecha", 110), ("Comprobante", 90), ("Tipo", 70), ("Pagó", 130), ("Monto", 100)],
                  [[p["fecha"], f"P-{p['id']:06d}", "Anticipo" if p["tipo"] == "anticipo" else "Pago",
                    f"{p.get('pagador_nombres') or ''} {p.get('pagador_apellidos') or ''}".strip() or "—", _dinero(p["monto"])] for p in f["pagos"]])
    else:
        doc.parrafo("Todavía no hay pagos.", 10.5)
    if f.get("retraso"):
        doc.y -= 6
        doc.texto(MARGEN, doc.y, f"Atención: {f['retraso']}", 11, negrita=True, color=NARANJA)
        doc.y -= 20
    return doc.bytes()


def cobros_pdf(titulo: str, r: dict, meses: list[list[str]], filas: list[list[str]]) -> bytes:
    """Archivo de cobros de un mes o de un año: los totales, el resumen por mes (si es un año) y cada cobro."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Cobros de {titulo} generado el {generado}")
    _encabezado(doc, "Archivo de cobros", titulo)
    doc.rectangulo(MARGEN, doc.y - 46, ANCHO - 2 * MARGEN, 52, (0.99, 0.94, 0.90))
    doc.texto(MARGEN + 16, doc.y - 14, "TOTAL COBRADO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 16, doc.y - 36, _dinero(r["total"]), 20, negrita=True, color=NARANJA)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 14, "COBROS", 8.5, negrita=True, color=GRIS)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 34, str(r["cobros"]), 14, negrita=True)
    doc.y -= 74
    _seccion(doc, "Por forma de pago", [("Efectivo", _dinero(r["efectivo"])), ("Tarjeta", _dinero(r["tarjeta"])),
                                        ("Transferencia", _dinero(r["transferencia"]))])
    if meses:
        doc.espacio(60)
        doc.texto(MARGEN, doc.y, "Por mes", 12, negrita=True)
        doc.y -= 22
        doc.tabla([("Mes", 230), ("Cobros", 100), ("Total", 170)], meses)
        doc.y -= 10
    doc.espacio(60)
    doc.texto(MARGEN, doc.y, "Cobros", 12, negrita=True)
    doc.y -= 22
    doc.tabla([("Factura", 55), ("Fecha", 85), ("Concepto", 122), ("Pagó", 95), ("Forma", 75), ("Monto", 68)], filas, tamano=8.5)
    return doc.bytes()


def cierre_pdf(c: dict) -> bytes:
    """Cierre de caja del día: lo cobrado por forma de pago y el efectivo contado."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Cierre de caja {c['fecha']} generado el {generado}")
    _encabezado(doc, "Cierre de caja del día", c["fecha"])
    _seccion(doc, "Resumen del día", [
        ("Cobros del día", str(c["cobros"])),
        ("Total cobrado", _dinero(c["total"])),
        ("Efectivo", _dinero(c["efectivo"])),
        ("Tarjeta", _dinero(c["tarjeta"])),
        ("Transferencia", _dinero(c["transferencia"])),
    ])
    estado = "Cuadra" if abs(c["diferencia"]) < 0.005 else ("Sobra" if c["diferencia"] > 0 else "Falta")
    _seccion(doc, "Efectivo en caja", [
        ("Esperado", _dinero(c["efectivo"])),
        ("Contado", _dinero(c["efectivo_contado"])),
        ("Diferencia", f"{_dinero(c['diferencia'])} · {estado}"),
    ])
    if c.get("detalle"):
        doc.espacio(40)
        doc.texto(MARGEN, doc.y, "Cobros", 12, negrita=True)
        doc.y -= 22
        doc.tabla([("Hora", 60), ("Comprobante", 85), ("Concepto", 190), ("Forma", 80), ("Monto", 85)],
                  [[d["fecha"][11:16], d["numero"], d["concepto"], d["metodo"], _dinero(d["monto"])] for d in c["detalle"]])
    _seccion(doc, "Registro", [("Cerró", c.get("cerrado_por") or "—"), ("Cerrado el", c.get("cerrado_en") or "—"), ("Notas", c.get("notas") or "—")])
    return doc.bytes()


def boleta_pdf(b: dict) -> bytes:
    """Boleta de pago de un empleado: sueldo base, comisión, bono, descuentos de ley y neto pagado."""
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{NOMBRE_TALLER} · Boleta de pago {b['numero']} generada el {generado}")
    _encabezado(doc, "Boleta de pago al personal", b["numero"])

    doc.rectangulo(MARGEN, doc.y - 46, ANCHO - 2 * MARGEN, 52, (0.99, 0.94, 0.90))
    doc.texto(MARGEN + 16, doc.y - 14, "NETO PAGADO", 8.5, negrita=True, color=GRIS)
    doc.texto(MARGEN + 16, doc.y - 36, _dinero(b["total"]), 20, negrita=True, color=NARANJA)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 14, "MES", 8.5, negrita=True, color=GRIS)
    doc.texto(ANCHO - MARGEN - 190, doc.y - 32, b["mes"], 11.5)
    doc.y -= 74

    _seccion(doc, "Empleado", [("Nombre", b["empleado"]), ("Puesto", b["puesto"])])
    _seccion(doc, "Ingresos", [
        ("Sueldo base", _dinero(b["sueldo_base"])),
        ("Comisión", _dinero(b["comision"])),
        ("Cómo se calculó", b["detalle_comision"]),
        ("Bono", _dinero(b["bono"])),
    ])
    _seccion(doc, "Descuentos", [
        (f"IHSS ({b['tasa_ihss']})", _dinero(b["ihss"])),
        (f"RAP ({b['tasa_rap']})", _dinero(b["rap"])),
    ])
    _seccion(doc, "Pago", [
        ("Neto pagado", _dinero(b["total"])),
        ("Forma de pago", b["metodo"] + (f" · {b['referencia']}" if b.get("referencia") else "")),
        ("Pagado por", b.get("pagado_por") or "—"),
        ("Fecha", b["fecha"]),
        ("Nota", b.get("nota") or "—"),
    ])
    doc.espacio(14)
    doc.parrafo("Documento interno del taller. Los descuentos de ley se calculan sobre el sueldo base.", 9)
    return doc.bytes()


def factura_sar_pdf(f: dict) -> bytes:
    """Factura con los requisitos del SAR: datos y RTN del emisor, CAI, número correlativo, fecha,
    datos del cliente, detalle, descuentos, importes gravado y exento, ISV 15 % y 18 %, total en letras,
    rango autorizado y fecha límite de emisión."""
    from facturacion import COPIAS, LEYENDA, fecha_corta

    e = f["emisor"]
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = _Documento(f"{e['razon_social']} · Factura {f['numero']} · impresa el {generado}")
    doc.membrete("Factura")
    doc.texto(ANCHO - MARGEN - 150, ALTO - 44, "FACTURA No.", 8.5, negrita=True, color=(1, 0.93, 0.88))
    doc.texto(ANCHO - MARGEN - 150, ALTO - 62, f["numero"], 13, negrita=True, color=(1, 1, 1))
    doc.y = ALTO - 112

    # Emisor (izquierda) y datos de la factura (derecha)
    arriba = doc.y
    doc.texto(MARGEN, doc.y, e["razon_social"], 12, negrita=True)
    doc.y -= 15
    doc.texto(MARGEN, doc.y, f"RTN {e['rtn']}", 10)
    doc.y -= 14
    for renglon in _partir(e["direccion"], 9.5, 270):
        doc.texto(MARGEN, doc.y, renglon, 9.5, color=GRIS)
        doc.y -= 12.5
    doc.texto(MARGEN, doc.y, f"Tel. {e['telefono']} · {e['correo']}", 9.5, color=GRIS)
    izquierda = doc.y
    x = MARGEN + 300
    doc.y = arriba
    for etiqueta, valor in (("CAI", f["cai"]), ("Fecha de emisión", datetime.fromisoformat(f["fecha"][:19].replace(" ", "T")).strftime("%d/%m/%Y %H:%M")),
                            ("Fecha límite de emisión", fecha_corta(f["fecha_limite"]))):
        doc.texto(x, doc.y, etiqueta.upper(), 7.5, negrita=True, color=GRIS)
        doc.texto(x, doc.y - 12, valor, 9.5, negrita=etiqueta == "CAI")
        doc.y -= 28
    doc.y = min(doc.y, izquierda) - 14
    doc.linea(doc.y + 6)
    doc.y -= 12

    if f.get("anulada"):
        doc.rectangulo(MARGEN, doc.y - 30, ANCHO - 2 * MARGEN, 36, (0.99, 0.90, 0.90))
        doc.texto(MARGEN + 14, doc.y - 18, f"FACTURA ANULADA · {f.get('motivo_anulacion') or ''}", 12, negrita=True, color=(0.75, 0.1, 0.1))
        doc.y -= 46

    def titulo(texto: str) -> None:
        doc.espacio(40)
        doc.texto(MARGEN, doc.y, texto, 11.5, negrita=True)
        doc.y -= 7
        doc.linea(doc.y)
        doc.y -= 15

    def pares(columna: list[tuple[str, str]], x: float, ancho_etiqueta: float = 70) -> float:
        """Etiqueta y valor en renglones cortos; devuelve hasta dónde bajó."""
        y = doc.y
        for etiqueta, valor in columna:
            doc.texto(x, y, etiqueta.upper(), 7.5, negrita=True, color=GRIS)
            doc.texto(x + ancho_etiqueta, y, valor, 9.5)
            y -= 14
        return y

    # Cliente (izquierda) y datos de exoneración (derecha), como en la factura impresa
    titulo("Cliente")
    izquierda = pares([
        ("Nombre", f["cliente_nombre"]),
        ("RTN", f["cliente_rtn"] or "Consumidor final"),
        *([("Identidad", f["identidad"])] if f.get("identidad") else []),
        *([("Correo", f["correo"])] if f.get("correo") else []),
    ], MARGEN, 62)
    derecha = pares([
        ("No. orden de compra exenta", "—"),
        ("No. constancia de exonerado", "—"),
        ("No. registro SAG", "—"),
    ], MARGEN + 300, 150)
    doc.y = min(izquierda, derecha) - 8

    doc.espacio(60)
    doc.tabla([("Descripción", 230), ("Cant.", 45), ("Precio unit.", 85), ("Descuento", 70), ("Total", 70)], f["lineas"])

    # Totales a la derecha, como los pide el SAR
    filas = [
        ("Subtotal", f["subtotal"]),
        ("Descuentos y rebajas otorgados", f["descuento"]),
        ("Importe exonerado", 0),
        ("Importe exento", f["exento"]),
        ("Importe gravado 15 %", f["gravado_15"]),
        ("Importe gravado 18 %", 0),
        ("ISV 15 %", f["isv_15"]),
        ("ISV 18 %", 0),
    ]
    doc.espacio(14 * len(filas) + 50)
    for etiqueta, valor in filas:
        doc.texto(ANCHO - MARGEN - 260, doc.y, etiqueta, 9, color=GRIS)
        doc.texto(ANCHO - MARGEN - 90, doc.y, _dinero(valor), 9)
        doc.y -= 13.5
    doc.y -= 8
    doc.rectangulo(ANCHO - MARGEN - 270, doc.y - 8, 270, 24, (0.99, 0.94, 0.90))
    doc.texto(ANCHO - MARGEN - 260, doc.y, "TOTAL A PAGAR", 10, negrita=True)
    doc.texto(ANCHO - MARGEN - 90, doc.y, _dinero(f["total"]), 11, negrita=True, color=NARANJA)
    doc.y -= 26
    doc.parrafo(f"Valor en letras: {f['total_letras']}", 9.5)
    doc.y -= 4

    # Forma de pago, código de descuento y estado de la cuenta, en renglones cortos
    titulo("Forma de pago")
    detalle = [*f["forma"], ("Registró", f.get("registrado_por") or "—")]
    if f.get("codigo_descuento"):
        detalle.append(("Código de descuento", f"{f['codigo_descuento']} (−{_dinero(f['descuento'])})"))
    doc.parrafo(" · ".join(f"{etiqueta}: {valor}" for etiqueta, valor in detalle), 9.5)
    if f.get("referencia"):
        doc.y -= 4
        titulo("Estado de la cuenta")
        doc.parrafo(" · ".join(f"{etiqueta}: {valor}" for etiqueta, valor in f["referencia"]), 9.5)

    # Pie fiscal: rango autorizado, fecha límite y leyendas
    doc.espacio(70)
    doc.y -= 6
    doc.linea(doc.y + 6)
    doc.y -= 10
    doc.parrafo(f"Rango autorizado: del {f['rango_desde']} al {f['rango_hasta']} · Fecha límite de emisión: {fecha_corta(f['fecha_limite'])}", 8.5)
    doc.parrafo(f"CAI {f['cai']} · {COPIAS}", 8.5)
    doc.y -= 2
    doc.texto(MARGEN, doc.y, LEYENDA, 10, negrita=True, color=NARANJA)
    doc.y -= 16
    return doc.bytes()
