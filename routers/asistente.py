from fastapi import APIRouter, Depends

from asistente import responder
from database import obtener_conexion
from modelos import PreguntaAsistente, RespuestaAsistente
from seguridad import obtener_usuario_actual

# Asistente virtual: cualquier cuenta le pregunta y recibe solo lo que su rol puede ver
router = APIRouter(prefix="/asistente", tags=["Asistente virtual"])


@router.post("", response_model=RespuestaAsistente)
def preguntar(datos: PreguntaAsistente, usuario: dict = Depends(obtener_usuario_actual)):
    """Responde una pregunta escrita en español con los datos del taller."""
    with obtener_conexion() as con:
        return responder(con, usuario, datos.pregunta)
