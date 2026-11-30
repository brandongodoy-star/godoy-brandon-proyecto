from typing import Literal

from fastapi import APIRouter, Depends, Response

from database import obtener_conexion
from modelos import ReporteRespuesta, ResolverEntrada
from excel import hoja_xlsx
from pdf import listado_pdf
from repositorios import RepositorioReporte
from seguridad import solo_administrador, solo_personal

# Reportes de todos los mecánicos, para administración y recepción
router = APIRouter(prefix="/reportes", tags=["Reportes"], dependencies=[Depends(solo_personal)])


@router.get("", response_model=list[ReporteRespuesta])
def listar_reportes(estado: Literal["abierto", "resuelto"] | None = None):
    with obtener_conexion() as con:
        return RepositorioReporte(con).listar(estado=estado)


def respuesta_pdf(contenido: bytes, nombre: str) -> Response:
    """El PDF se abre en el navegador; al guardarlo se llama como `nombre` (por ejemplo «reporte-3.pdf»)."""
    return Response(
        content=contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nombre}"'},
    )


@router.get("/{reporte_id}/pdf", response_class=Response)
def pdf_del_reporte(reporte_id: int):
    """Copia en PDF que se guardó al enviar el reporte."""
    with obtener_conexion() as con:
        return respuesta_pdf(RepositorioReporte(con).pdf(reporte_id), f"reporte-{reporte_id}.pdf")


@router.post("/{reporte_id}/resolver", response_model=ReporteRespuesta)
def resolver_reporte(reporte_id: int, datos: ResolverEntrada | None = None):
    """Si es el reporte de un líder, se puede bajar la fama del reportado (créditos enteros)."""
    datos = datos or ResolverEntrada()
    with obtener_conexion() as con:
        return RepositorioReporte(con).resolver(reporte_id, datos.penalizacion, datos.comentario)


EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TIPOS = {"equipo": "Equipo o herramienta", "repuestos": "Faltan repuestos", "seguridad": "Seguridad", "otro": "Otro", "desempeno": "Del líder"}


def respuesta_excel(contenido: bytes, nombre: str) -> Response:
    return Response(content=contenido, media_type=EXCEL, headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


@router.get("/excel", response_class=Response, dependencies=[Depends(solo_administrador)])
def reportes_en_excel():
    """Todos los reportes en una hoja de Excel (solo administración)."""
    with obtener_conexion() as con:
        reportes = RepositorioReporte(con).listar()
    filas = [[r["id"], r["fecha"], TIPOS[r["tipo"]], r["titulo"], r["descripcion"], r["mecanico"], r["sobre_mecanico"],
              r["orden_id"], "Resuelto" if r["estado"] == "resuelto" else "Abierto", r["penalizacion"], r["comentario"]] for r in reportes]
    columnas = ["#", "Fecha", "Tipo", "Título", "Descripción", "Enviado por", "Sobre", "Proyecto", "Estado", "Créditos bajados", "Comentario"]
    return respuesta_excel(hoja_xlsx("Reportes", columnas, filas), "reportes.xlsx")


@router.get("/listado.pdf", response_class=Response, dependencies=[Depends(solo_administrador)])
def reportes_en_pdf():
    """Todos los reportes en un solo PDF (solo administración)."""
    with obtener_conexion() as con:
        reportes = RepositorioReporte(con).listar()
    filas = [[f"#{r['id']}", r["fecha"][:10], TIPOS[r["tipo"]], r["titulo"], r["mecanico"], "Resuelto" if r["estado"] == "resuelto" else "Abierto"]
             for r in reportes]
    contenido = listado_pdf("Listado de reportes", "Reportes enviados por los mecánicos",
                            [("#", 35), ("Fecha", 65), ("Tipo", 95), ("Título", 150), ("Enviado por", 95), ("Estado", 60)], filas)
    return respuesta_pdf(contenido, "listado-de-reportes.pdf")
