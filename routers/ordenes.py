from fastapi import APIRouter, Depends, Response, status

from database import obtener_conexion
from modelos import (
    AvanceEntrada,
    CalificacionEntrada,
    DetalleEntrada,
    DetalleRespuesta,
    EstadoOrden,
    MensajeRespuesta,
    MiembroEquipo,
    OrdenEntrada,
    OrdenRespuesta,
    TotalOrden,
)
from repositorios import RepositorioDetalle, RepositorioOrden
from repositorios import factura_del_proyecto
from routers.reportes import respuesta_pdf
from seguridad import solo_personal

router = APIRouter(
    prefix="/ordenes", tags=["Órdenes de servicio"], dependencies=[Depends(solo_personal)]
)


# ---------- La orden ----------
@router.get("", response_model=list[OrdenRespuesta])
def listar_ordenes(estado: EstadoOrden | None = None, vehiculo_id: int | None = None):
    with obtener_conexion() as con:
        return RepositorioOrden(con).obtener_todos(estado=estado, vehiculo_id=vehiculo_id)


@router.get("/{orden_id}", response_model=OrdenRespuesta)
def obtener_orden(orden_id: int):
    with obtener_conexion() as con:
        return RepositorioOrden(con).obtener_por_id(orden_id)


@router.post("", response_model=OrdenRespuesta, status_code=status.HTTP_201_CREATED)
def crear_orden(datos: OrdenEntrada):
    with obtener_conexion() as con:
        return RepositorioOrden(con).crear(datos.model_dump(mode="json"))


@router.put("/{orden_id}", response_model=OrdenRespuesta)
def actualizar_orden(orden_id: int, datos: OrdenEntrada):
    with obtener_conexion() as con:
        return RepositorioOrden(con).actualizar(orden_id, datos.model_dump(mode="json"))


@router.delete("/{orden_id}", response_model=MensajeRespuesta)
def eliminar_orden(orden_id: int):
    with obtener_conexion() as con:
        RepositorioOrden(con).eliminar(orden_id)
    return {"mensaje": "Orden eliminada y repuestos devueltos al inventario"}


@router.post("/{orden_id}/avanzar", response_model=OrdenRespuesta)
def avanzar_estado(orden_id: int, datos: AvanceEntrada | None = None):
    calificacion = datos.calificacion if datos else None
    with obtener_conexion() as con:
        return RepositorioOrden(con).avanzar_estado(orden_id, calificacion)


@router.post("/{orden_id}/calificar", response_model=OrdenRespuesta)
def calificar_orden(orden_id: int, datos: CalificacionEntrada):
    """Califica al líder de un trabajo listo o ya entregado. No cambia el estado del proyecto."""
    with obtener_conexion() as con:
        return RepositorioOrden(con).calificar(orden_id, datos.calificacion)


@router.get("/{orden_id}/total", response_model=TotalOrden)
def calcular_total(orden_id: int):
    with obtener_conexion() as con:
        return RepositorioOrden(con).calcular_total(orden_id)


# ---------- Repuestos usados en la orden ----------
@router.get("/{orden_id}/repuestos", response_model=list[DetalleRespuesta])
def listar_repuestos_de_orden(orden_id: int):
    with obtener_conexion() as con:
        return RepositorioDetalle(con).obtener_de_orden(orden_id)


@router.post(
    "/{orden_id}/repuestos", response_model=DetalleRespuesta, status_code=status.HTTP_201_CREATED
)
def agregar_repuesto(orden_id: int, datos: DetalleEntrada, usuario: dict = Depends(solo_personal)):
    with obtener_conexion() as con:
        return RepositorioDetalle(con).agregar(orden_id, datos.repuesto_id, datos.cantidad, usuario["username"])


@router.delete("/{orden_id}/repuestos/{detalle_id}", response_model=MensajeRespuesta)
def quitar_repuesto(orden_id: int, detalle_id: int, usuario: dict = Depends(solo_personal)):
    with obtener_conexion() as con:
        RepositorioDetalle(con).quitar(orden_id, detalle_id, usuario["username"])
    return {"mensaje": "Repuesto quitado y devuelto al inventario"}


@router.get("/{orden_id}/equipo", response_model=list[MiembroEquipo])
def ver_equipo(orden_id: int):
    """Líder y acompañantes, con la tarea y el resultado que el líder dio a cada uno."""
    with obtener_conexion() as con:
        return RepositorioOrden(con).equipo_detallado(orden_id)


@router.get("/{orden_id}/factura", response_class=Response)
def factura(orden_id: int):
    """Factura del proyecto en PDF: diagnóstico, equipo, repuestos, mano de obra, pagos y saldo."""
    with obtener_conexion() as con:
        return respuesta_pdf(factura_del_proyecto(con, orden_id), f"factura-FAC-{orden_id:06d}.pdf")
