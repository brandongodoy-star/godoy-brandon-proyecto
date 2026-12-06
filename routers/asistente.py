from fastapi import APIRouter, Depends

from database import obtener_conexion
from ia import responder_con_ia
from modelos import PreguntaAsistente, RespuestaAsistente
from seguridad import obtener_usuario_actual

# Asistente virtual: cualquier cuenta le pregunta y recibe solo lo que su rol puede ver
router = APIRouter(prefix="/asistente", tags=["Asistente virtual"])


@router.post("", response_model=RespuestaAsistente)
def preguntar(datos: PreguntaAsistente, usuario: dict = Depends(obtener_usuario_actual)):
    """Responde una pregunta escrita en español con los datos del taller (con IA si está configurada)."""
    historial = [m.model_dump() for m in datos.historial]
    with obtener_conexion() as con:
        return responder_con_ia(con, usuario, datos.pregunta, historial)
