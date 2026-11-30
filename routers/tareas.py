from fastapi import APIRouter, Depends, status

from database import obtener_conexion
from modelos import (
    AvisoAuxiliarEntrada,
    AvisoAuxiliarRespuesta,
    AuxiliarRespuesta,
    MensajeAuxiliarRespuesta,
    MensajeDeAuxiliar,
    PedidoRespuesta,
    EstadoTarea,
    MensajeRespuesta,
    RealizadaEntrada,
    TareaEntrada,
    TareaRespuesta,
)
from repositorios import RepositorioAvisoAuxiliar, RepositorioMensajeAuxiliar, RepositorioPedido, RepositorioTarea
from seguridad import solo_auxiliar, solo_personal

# Recepción y administración asignan las tareas de traslado y ven cómo van
router = APIRouter(prefix="/tareas", tags=["Tareas de traslado"], dependencies=[Depends(solo_personal)])


@router.get("", response_model=list[TareaRespuesta])
def listar_tareas(estado: EstadoTarea | None = None):
    with obtener_conexion() as con:
        return RepositorioTarea(con).listar(estado)


@router.get("/auxiliares", response_model=list[AuxiliarRespuesta])
def listar_auxiliares():
    """Cuentas de auxiliar a las que se les puede asignar una tarea."""
    with obtener_conexion() as con:
        return RepositorioTarea(con).auxiliares()


@router.post("", response_model=TareaRespuesta, status_code=status.HTTP_201_CREATED)
def crear_tarea(datos: TareaEntrada, usuario: dict = Depends(solo_personal)):
    with obtener_conexion() as con:
        return RepositorioTarea(con).crear_de_recepcion(datos.model_dump(), usuario["username"])


@router.delete("/{tarea_id}", response_model=MensajeRespuesta)
def cancelar_tarea(tarea_id: int):
    with obtener_conexion() as con:
        RepositorioTarea(con).cancelar(tarea_id)
    return {"mensaje": "Tarea cancelada"}


# Área del auxiliar de operaciones y traslado: su bandeja y sus trabajos
router_auxiliar = APIRouter(prefix="/auxiliar", tags=["Área del auxiliar"])


@router_auxiliar.get("/tareas", response_model=list[TareaRespuesta])
def mis_tareas(usuario: dict = Depends(solo_auxiliar)):
    """Las tareas que tiene y las pendientes que todavía no tienen auxiliar."""
    with obtener_conexion() as con:
        return RepositorioTarea(con).de_auxiliar(usuario["id"])


@router_auxiliar.post("/tareas/{tarea_id}/aceptar", response_model=TareaRespuesta)
def aceptar_tarea(tarea_id: int, usuario: dict = Depends(solo_auxiliar)):
    with obtener_conexion() as con:
        return RepositorioTarea(con).aceptar(tarea_id, usuario["id"])


@router_auxiliar.post("/tareas/{tarea_id}/realizada", response_model=TareaRespuesta)
def marcar_realizada(tarea_id: int, datos: RealizadaEntrada | None = None, usuario: dict = Depends(solo_auxiliar)):
    """Queda registrado que el trabajo se hizo. Si era recibir producto, entra al almacén."""
    nota = datos.nota if datos else None
    with obtener_conexion() as con:
        return RepositorioTarea(con).realizar(tarea_id, usuario["id"], nota)


# ---------- Ayudantes: pedidos que llegan, reportes y mensajes con recepción ----------
@router_auxiliar.get("/pedidos", response_model=list[PedidoRespuesta])
def pedidos_por_recibir(_: dict = Depends(solo_auxiliar)):
    """Lo que viene en camino al taller y lo último que llegó."""
    with obtener_conexion() as con:
        pedidos = RepositorioPedido(con).listar()
    return [p for p in pedidos if p["estado"] != "pedido"][:30]


@router_auxiliar.post("/pedidos/{pedido_id}/recibido", response_model=PedidoRespuesta)
def confirmar_llegada(pedido_id: int, usuario: dict = Depends(solo_auxiliar)):
    """El ayudante recibe el pedido del proveedor: entra al almacén."""
    with obtener_conexion() as con:
        return RepositorioPedido(con).recibir(pedido_id, usuario["username"])


@router_auxiliar.get("/avisos", response_model=list[AvisoAuxiliarRespuesta])
def mis_avisos(usuario: dict = Depends(solo_auxiliar)):
    with obtener_conexion() as con:
        return RepositorioAvisoAuxiliar(con).listar(usuario["id"])


@router_auxiliar.post("/avisos", response_model=AvisoAuxiliarRespuesta, status_code=status.HTTP_201_CREATED)
def enviar_aviso(datos: AvisoAuxiliarEntrada, usuario: dict = Depends(solo_auxiliar)):
    """Reporte o aviso para mantener al tanto a la administración."""
    with obtener_conexion() as con:
        return RepositorioAvisoAuxiliar(con).enviar(usuario, datos.model_dump())


@router_auxiliar.get("/mensajes", response_model=list[MensajeAuxiliarRespuesta])
def mis_mensajes(usuario: dict = Depends(solo_auxiliar)):
    with obtener_conexion() as con:
        return RepositorioMensajeAuxiliar(con).listar(usuario["id"])


@router_auxiliar.post("/mensajes", response_model=MensajeAuxiliarRespuesta, status_code=status.HTTP_201_CREATED)
def escribir_a_recepcion(datos: MensajeDeAuxiliar, usuario: dict = Depends(solo_auxiliar)):
    with obtener_conexion() as con:
        return RepositorioMensajeAuxiliar(con).escribir_a_recepcion(usuario, datos.model_dump())


@router_auxiliar.post("/mensajes/leer-todos", response_model=MensajeRespuesta)
def leer_todos(usuario: dict = Depends(solo_auxiliar)):
    with obtener_conexion() as con:
        cantidad = RepositorioMensajeAuxiliar(con).marcar_todos(usuario["id"])
    return {"mensaje": f"{cantidad} mensajes marcados como leídos"}


@router_auxiliar.post("/mensajes/{mensaje_id}/leido", response_model=MensajeRespuesta)
def leer_mensaje(mensaje_id: int, usuario: dict = Depends(solo_auxiliar)):
    with obtener_conexion() as con:
        RepositorioMensajeAuxiliar(con).marcar_leido(mensaje_id, usuario["id"])
    return {"mensaje": "Mensaje leído"}
