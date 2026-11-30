from datetime import date

from fastapi import APIRouter, Depends, Response, status

from database import obtener_conexion
from modelos import CierreEntrada, CierreRespuesta, MensajeRespuesta, ResumenCaja
from repositorios import RepositorioCaja
from routers.reportes import respuesta_pdf
from seguridad import solo_administrador, solo_personal

# Cierre de caja: al final del día se cuadra lo cobrado. Con la caja cerrada no se registran más cobros ese día.
router = APIRouter(prefix="/caja", tags=["Cierre de caja"], dependencies=[Depends(solo_personal)])


@router.get("/resumen", response_model=ResumenCaja)
def resumen_del_dia(fecha: date | None = None):
    """Lo cobrado en el día (hoy si no se indica), por forma de pago, y si ya se cerró."""
    with obtener_conexion() as con:
        return RepositorioCaja(con).resumen((fecha or date.today()).isoformat())


@router.post("/cierres", response_model=CierreRespuesta, status_code=status.HTTP_201_CREATED)
def cerrar_caja(datos: CierreEntrada, usuario: dict = Depends(solo_personal)):
    with obtener_conexion() as con:
        return RepositorioCaja(con).cerrar(
            (datos.fecha or date.today()).isoformat(), datos.efectivo_contado, datos.notas, usuario["username"]
        )


@router.get("/cierres", response_model=list[CierreRespuesta])
def historial_de_cierres():
    with obtener_conexion() as con:
        return RepositorioCaja(con).listar()


@router.get("/cierres/{cierre_id}/pdf", response_class=Response)
def pdf_del_cierre(cierre_id: int):
    with obtener_conexion() as con:
        return respuesta_pdf(RepositorioCaja(con).pdf(cierre_id), f"cierre-de-caja-{cierre_id}.pdf")


@router.delete("/cierres/{cierre_id}", response_model=MensajeRespuesta, dependencies=[Depends(solo_administrador)])
def reabrir_caja(cierre_id: int):
    """Solo la administración: deshace el cierre para poder registrar más cobros ese día."""
    with obtener_conexion() as con:
        RepositorioCaja(con).reabrir(cierre_id)
    return {"mensaje": "Caja reabierta"}
