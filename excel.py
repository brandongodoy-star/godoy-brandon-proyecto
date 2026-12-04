"""Genera hojas de Excel (.xlsx) sin librerías externas.

Un .xlsx es un ZIP con unos XML adentro: aquí se arma lo mínimo para una hoja con encabezado en
negrita, la fila de títulos fija al hacer scroll y columnas de un ancho cómodo.
"""

import io
import zipfile
from xml.sax.saxutils import escape


def _columna(numero: int) -> str:
    """0 → A, 25 → Z, 26 → AA…"""
    letras = ""
    numero += 1
    while numero:
        numero, resto = divmod(numero - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def _celda(fila: int, columna: int, valor, negrita: bool = False) -> str:
    referencia = f"{_columna(columna)}{fila}"
    estilo = ' s="1"' if negrita else ""
    if isinstance(valor, bool) or valor is None:
        valor = "" if valor is None else ("Sí" if valor else "No")
    if isinstance(valor, (int, float)):
        return f'<c r="{referencia}"{estilo}><v>{valor}</v></c>'
    return f'<c r="{referencia}" t="inlineStr"{estilo}><is><t xml:space="preserve">{escape(str(valor))}</t></is></c>'


def hoja_xlsx(nombre_hoja: str, columnas: list[str], filas: list[list], pie: list[list] | None = None) -> bytes:
    """Hoja con encabezado; `pie` son filas en negrita al final (por ejemplo, los totales)."""
    pie = [fila + [None] * (len(columnas) - len(fila)) for fila in (pie or [])]
    todas = filas + pie
    anchos = [
        min(60, max(10, len(str(titulo)) + 2, *(len(str(f[i] if f[i] is not None else "")) + 2 for f in todas)))
        for i, titulo in enumerate(columnas)
    ]
    columnas_xml = "".join(f'<col min="{i + 1}" max="{i + 1}" width="{ancho}" customWidth="1"/>' for i, ancho in enumerate(anchos))
    renglones = [f'<row r="1">{"".join(_celda(1, i, t, negrita=True) for i, t in enumerate(columnas))}</row>']
    for n, fila in enumerate(filas, start=2):
        renglones.append(f'<row r="{n}">{"".join(_celda(n, i, v) for i, v in enumerate(fila))}</row>')
    for n, fila in enumerate(pie, start=len(filas) + 2):
        renglones.append(f'<row r="{n}">{"".join(_celda(n, i, v, negrita=True) for i, v in enumerate(fila))}</row>')
    hoja = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        "</sheetView></sheetViews>"
        f"<cols>{columnas_xml}</cols>"
        f'<sheetData>{"".join(renglones)}</sheetData></worksheet>'
    )
    archivos = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"
        ),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets><sheet name="{escape(nombre_hoja[:31])}" sheetId="1" r:id="rId1"/></sheets></workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            "</Relationships>"
        ),
        "xl/styles.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
            '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
            "</styleSheet>"
        ),
        "xl/worksheets/sheet1.xml": hoja,
    }
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as libro:
        for nombre, contenido in archivos.items():
            libro.writestr(nombre, contenido)
    return salida.getvalue()
