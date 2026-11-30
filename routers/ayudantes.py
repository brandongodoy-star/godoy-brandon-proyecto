from fastapi import APIRouter, Depends, status

from database import obtener_conexion
from modelos import AvisoAuxiliarRespuesta, MensajeAAuxiliares, MensajeAuxiliarRespuesta, MensajeRespuesta
from repositorios import RepositorioAvisoAuxiliar, RepositorioMensajeAuxiliar
from seguridad import solo_personal

# Lo que recepción y administración ven de los ayudantes: sus reportes y avisos, y la mensajería con ellos
router = APIRouter(tags=["Ayudantes"], dependencies=[Depends(solo_personal)])


@router.get("/avisos-auxiliares", response_model=list[AvisoAuxiliarRespuesta])
def avisos_de_ayudantes():
    with obtener_conexion() as con:
        return RepositorioAvisoAuxiliar(con).listar()


@router.post("/avisos-auxiliares/{aviso_id}/visto", response_model=AvisoAuxiliarRespuesta)
def marcar_aviso_visto(aviso_id: int):
    with obtener_conexion() as con:
        return RepositorioAvisoAuxiliar(con).marcar_visto(aviso_id)


@router.get("/mensajes-auxiliares", response_model=list[MensajeAuxiliarRespuesta])
def mensajes_con_ayudantes():
    with obtener_conexion() as con:
        return RepositorioMensajeAuxiliar(con).listar()


@router.post("/mensajes-auxiliares", response_model=list[MensajeAuxiliarRespuesta], status_code=status.HTTP_201_CREATED)
def escribir_a_ayudantes(datos: MensajeAAuxiliares, usuario: dict = Depends(solo_personal)):
    contenido = datos.model_dump(exclude={"usuario_ids"})
    with obtener_conexion() as con:
        return RepositorioMensajeAuxiliar(con).enviar(datos.usuario_ids, contenido, usuario["nombre"] or usuario["username"])


@router.post("/mensajes-auxiliares/{mensaje_id}/leido", response_model=MensajeRespuesta)
def leer_mensaje_de_ayudante(mensaje_id: int):
    with obtener_conexion() as con:
        RepositorioMensajeAuxiliar(con).marcar_leido_por_recepcion(mensaje_id)
    return {"mensaje": "Mensaje leído"}
