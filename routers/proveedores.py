from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Response, status

from database import obtener_conexion
from modelos import (
    CorreoRespuesta,
    DanoEntrada,
    EnCaminoEntrada,
    EstadoPedido,
    FacturaPedidoEntrada,
    MensajeRespuesta,
    PedidoEntrada,
    PedidoRespuesta,
    ProveedorEntrada,
    ProveedorRespuesta,
)
from repositorios import RepositorioPedido, RepositorioProveedor
from routers.reportes import respuesta_excel, respuesta_pdf
from seguridad import solo_administrador, solo_personal

# Proveedores y pedidos de producto nuevo. Recepción y administración piden y siguen el envío;
# solo la administración marca «recibido» y reporta lo que llegó dañado.
router = APIRouter(tags=["Proveedores y pedidos"], dependencies=[Depends(solo_personal)])


@router.get("/proveedores", response_model=list[ProveedorRespuesta])
def listar_proveedores():
    with obtener_conexion() as con:
        return RepositorioProveedor(con).listar()


@router.post("/proveedores", response_model=ProveedorRespuesta, status_code=status.HTTP_201_CREATED)
def crear_proveedor(datos: ProveedorEntrada):
    with obtener_conexion() as con:
        repositorio = RepositorioProveedor(con)
        return repositorio.obtener_completo(repositorio.crear(datos.model_dump())["id"])


@router.put("/proveedores/{proveedor_id}", response_model=ProveedorRespuesta)
def actualizar_proveedor(proveedor_id: int, datos: ProveedorEntrada):
    with obtener_conexion() as con:
        repositorio = RepositorioProveedor(con)
        repositorio.actualizar(proveedor_id, datos.model_dump())
        return repositorio.obtener_completo(proveedor_id)


@router.delete("/proveedores/{proveedor_id}", response_model=MensajeRespuesta, dependencies=[Depends(solo_administrador)])
def eliminar_proveedor(proveedor_id: int):
    with obtener_conexion() as con:
        RepositorioProveedor(con).eliminar(proveedor_id)
    return {"mensaje": "Proveedor eliminado"}


@router.get("/pedidos", response_model=list[PedidoRespuesta])
def listar_pedidos(estado: EstadoPedido | None = None):
    """Historial de pedidos, del más reciente al más viejo."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).listar(estado)


@router.post("/pedidos", response_model=PedidoRespuesta, status_code=status.HTTP_201_CREATED)
def crear_pedido(datos: PedidoEntrada, usuario: dict = Depends(solo_personal)):
    with obtener_conexion() as con:
        return RepositorioPedido(con).crear_pedido(datos.model_dump(), usuario["username"])


@router.get("/pedidos/{pedido_id}", response_model=PedidoRespuesta)
def ver_pedido(pedido_id: int):
    with obtener_conexion() as con:
        return RepositorioPedido(con).obtener_completo(pedido_id)


@router.post("/pedidos/{pedido_id}/en-camino", response_model=PedidoRespuesta)
def pedido_en_camino(pedido_id: int, datos: EnCaminoEntrada, usuario: dict = Depends(solo_personal)):
    """El proveedor lo despachó: el camión que lo trae, el conductor y cuándo llega."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).en_camino(pedido_id, datos.model_dump(), usuario["username"])


@router.post("/pedidos/{pedido_id}/factura", response_model=PedidoRespuesta)
def factura_del_proveedor(pedido_id: int, datos: FacturaPedidoEntrada, usuario: dict = Depends(solo_personal)):
    """La tanda (lote) y el costo de cada producto, como vienen en la factura del proveedor. Una sola vez.
    Con la factura completa, el pedido se paga con el dinero de la empresa."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).registrar_factura(pedido_id, datos.model_dump(), usuario["username"])


@router.post("/pedidos/{pedido_id}/pago", response_model=PedidoRespuesta)
def pagar_pedido(pedido_id: int, usuario: dict = Depends(solo_personal)):
    """Se le paga al proveedor con el dinero de la empresa; queda el comprobante para la firma de quien pidió."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).pagar(pedido_id, usuario["username"])


@router.get("/pedidos/{pedido_id}/comprobante-pago", response_class=Response)
def comprobante_de_pago(pedido_id: int):
    with obtener_conexion() as con:
        return respuesta_pdf(RepositorioPedido(con).comprobante_de_pago(pedido_id), f"pago-{RepositorioPedido.numero_pago(pedido_id)}.pdf")


@router.get("/compras/{mes}/xlsx", response_class=Response)
def compras_del_mes(mes: Annotated[str, Path(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]):
    """Reporte en Excel de todo lo comprado en el mes («2026-11»): producto por producto y los totales."""
    with obtener_conexion() as con:
        return respuesta_excel(RepositorioPedido(con).hoja_del_mes(mes), f"compras-{mes}.xlsx")


@router.post("/pedidos/{pedido_id}/recibido", response_model=PedidoRespuesta)
def pedido_recibido(pedido_id: int, usuario: dict = Depends(solo_administrador)):
    """Solo la administración: el producto llegó y entra al almacén."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).recibir(pedido_id, usuario["username"])


@router.post("/pedidos/{pedido_id}/danos", response_model=PedidoRespuesta, status_code=status.HTTP_201_CREATED)
def reportar_dano(pedido_id: int, datos: DanoEntrada, usuario: dict = Depends(solo_administrador)):
    """Solo la administración: producto que llegó dañado (se descuenta del almacén)."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).reportar_dano(pedido_id, datos.model_dump(), usuario["username"])


@router.delete("/pedidos/{pedido_id}", response_model=MensajeRespuesta)
def cancelar_pedido(pedido_id: int):
    with obtener_conexion() as con:
        RepositorioPedido(con).cancelar(pedido_id)
    return {"mensaje": "Pedido cancelado"}


@router.get("/pedidos/{pedido_id}/pdf", response_class=Response)
def comprobante_de_pedido(pedido_id: int):
    """La «factura» del pedido: productos, códigos, tandas y el camión que lo transporta."""
    with obtener_conexion() as con:
        return respuesta_pdf(RepositorioPedido(con).pdf(pedido_id), f"pedido-{RepositorioPedido.codigo(pedido_id)}.pdf")


@router.get("/danos/{dano_id}/pdf", response_class=Response)
def reporte_de_dano(dano_id: int):
    with obtener_conexion() as con:
        return respuesta_pdf(RepositorioPedido(con).pdf_de_dano(dano_id), f"dano-DAN-{dano_id:06d}.pdf")


@router.get("/pedidos/{pedido_id}/correo", response_model=CorreoRespuesta)
def correo_al_proveedor(pedido_id: int, motivo: Literal["pedido", "recibido", "dano"] = "pedido", dano_id: int | None = None):
    """Mensaje para el proveedor con el correo del taller en copia (se abre en el programa de correo)."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).correo(pedido_id, motivo, dano_id)
