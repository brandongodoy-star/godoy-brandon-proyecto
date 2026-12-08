from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status

from database import obtener_conexion
from facturacion import RepositorioFacturacion
from modelos import (
    AnticipoRespuesta,
    ArchivoCobrosRespuesta,
    CobroDetalle,
    ComprobanteRespuesta,
    CobroProyecto,
    EntregaEntrada,
    EstadoPago,
    MensajeRespuesta,
    PagoEntrada,
    VentaEntrada,
    VentaRespuesta,
)
from repositorios import RepositorioArchivoCobros, RepositorioPago, RepositorioVenta, hoja_de_cobros
from routers.reportes import respuesta_excel, respuesta_pdf
from seguridad import solo_administrador, solo_personal

# Cobros: pagos y anticipos de los proyectos de taller, y venta de repuestos sueltos
router = APIRouter(tags=["Cobros"])


@router.get("/cobros", response_model=list[CobroProyecto], dependencies=[Depends(solo_personal)])
def listar_cobros(estado_pago: EstadoPago | None = None):
    with obtener_conexion() as con:
        return RepositorioPago(con).cobros(estado_pago)


@router.get("/cobros/historial", response_model=list[ComprobanteRespuesta], dependencies=[Depends(solo_personal)])
def historial_de_cobros():
    """Todos los cobros (pagos, anticipos y ventas) con su fecha, para agruparlos por año y mes."""
    with obtener_conexion() as con:
        return RepositorioPago(con).comprobantes()


@router.get("/cobros/archivo", response_model=list[ArchivoCobrosRespuesta], dependencies=[Depends(solo_personal)])
def archivo_de_cobros():
    """Los meses y los años que ya terminaron. Se guardan solos la primera vez que se piden."""
    with obtener_conexion() as con:
        return RepositorioArchivoCobros(con).listar()


@router.get("/cobros/archivo/{periodo}/{formato}", response_class=Response)
def descargar_archivo_de_cobros(
    periodo: Annotated[str, Path(pattern=r"^\d{4}(-(0[1-9]|1[0-2]))?$")], formato: Literal["pdf", "xlsx"],
    usuario: dict = Depends(solo_personal),
):
    """Todos los cobros de un mes («2026-11») o de un año («2026»), en PDF o en Excel (solo administración)."""
    if formato == "xlsx" and usuario["rol"] != "administrador":
        raise HTTPException(status_code=403, detail="Las hojas de Excel son solo para la administración")
    with obtener_conexion() as con:
        contenido = RepositorioArchivoCobros(con).documento(periodo, formato)
    return (respuesta_pdf if formato == "pdf" else respuesta_excel)(contenido, f"cobros-{periodo}.{formato}")


@router.get("/ordenes/{orden_id}/cobro", response_model=CobroDetalle, dependencies=[Depends(solo_personal)])
def ver_cobro(orden_id: int):
    with obtener_conexion() as con:
        return RepositorioPago(con).cobro(orden_id)


@router.post("/ordenes/{orden_id}/pagos", response_model=CobroDetalle, status_code=status.HTTP_201_CREATED)
def registrar_pago(orden_id: int, datos: PagoEntrada, usuario: dict = Depends(solo_personal)):
    """Pago o anticipo de un trabajo de taller, con los datos de quien paga."""
    with obtener_conexion() as con:
        return RepositorioPago(con).registrar(orden_id, datos.model_dump(), usuario["username"])


@router.post("/ordenes/{orden_id}/entregar", response_model=CobroDetalle)
def entregar_vehiculo(orden_id: int, datos: EntregaEntrada | None = None, usuario: dict = Depends(solo_personal)):
    """Entrega un trabajo listo. Si el cliente todavía debe, el saldo completo se cobra en ese momento."""
    with obtener_conexion() as con:
        pago = datos.pago.model_dump() if datos and datos.pago else None
        return RepositorioPago(con).entregar(orden_id, pago, usuario["username"])


@router.get("/anticipos", response_model=list[AnticipoRespuesta], dependencies=[Depends(solo_personal)])
def listar_anticipos():
    """Apartado de pagos anticipados: los abonos hechos antes de que el trabajo esté listo."""
    with obtener_conexion() as con:
        return RepositorioPago(con).anticipos()


@router.get("/pagos/{pago_id}/pdf", response_class=Response, dependencies=[Depends(solo_personal)])
def factura_de_pago(pago_id: int):
    """Factura en PDF que se guardó al registrar el pago o el anticipo."""
    with obtener_conexion() as con:
        contenido = RepositorioPago(con).pdf(pago_id)
        factura = RepositorioFacturacion(con).de_pago(pago_id)
        return respuesta_pdf(contenido, f"factura-{factura['numero'] if factura else f'P-{pago_id:06d}'}.pdf")


@router.get("/ventas/{venta_id}/pdf", response_class=Response, dependencies=[Depends(solo_personal)])
def factura_de_venta(venta_id: int):
    with obtener_conexion() as con:
        contenido = RepositorioVenta(con).pdf(venta_id)
        factura = RepositorioFacturacion(con).de_venta(venta_id)
        return respuesta_pdf(contenido, f"factura-{factura['numero'] if factura else f'V-{venta_id:06d}'}.pdf")


@router.get("/comprobantes", response_model=list[ComprobanteRespuesta], dependencies=[Depends(solo_administrador)])
def archivo_de_comprobantes():
    """Archivo de la administración: cada cobro con su factura en PDF y la nota del sistema."""
    with obtener_conexion() as con:
        return RepositorioPago(con).comprobantes()


@router.delete("/pagos/{pago_id}", response_model=MensajeRespuesta)
def anular_pago(pago_id: int, usuario: dict = Depends(solo_administrador)):
    """Solo la administración puede anular un pago registrado por error."""
    with obtener_conexion() as con:
        RepositorioPago(con).anular(pago_id, usuario["username"])
    return {"mensaje": "Pago anulado"}


@router.get("/ventas", response_model=list[VentaRespuesta], dependencies=[Depends(solo_personal)])
def listar_ventas():
    with obtener_conexion() as con:
        return RepositorioVenta(con).listar()


@router.post("/ventas", response_model=VentaRespuesta, status_code=status.HTTP_201_CREATED)
def vender_repuesto(datos: VentaEntrada, usuario: dict = Depends(solo_personal)):
    """Venta de un producto individual: se cobra y se descuenta del almacén."""
    with obtener_conexion() as con:
        return RepositorioVenta(con).vender(datos.model_dump(), usuario["username"])


@router.get("/comprobantes/excel", response_class=Response, dependencies=[Depends(solo_administrador)])
def comprobantes_en_excel():
    """Todos los cobros en una hoja de Excel, con la nota del sistema (solo administración)."""
    with obtener_conexion() as con:
        return respuesta_excel(hoja_de_cobros(RepositorioPago(con).comprobantes()), "cobros.xlsx")
