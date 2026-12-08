from fastapi import APIRouter, Depends, Path, Query, Response, status

from database import obtener_conexion
from excel import hoja_xlsx
from modelos import MensajeRespuesta, PagoPersonalEntrada, PagoPersonalRespuesta, PlanillaRespuesta
from pdf import listado_pdf
from planilla import RepositorioPlanilla, nombre_periodo, validar_periodo
from routers.reportes import respuesta_excel, respuesta_pdf
from seguridad import solo_administrador

# Planilla: solo la administración ve y paga los sueldos del personal
router = APIRouter(prefix="/planilla", tags=["Planilla"], dependencies=[Depends(solo_administrador)])
MES = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="El mes, como AAAA-MM")
COLUMNAS = ["Boleta", "Empleado", "Puesto", "Sueldo base", "Comisión", "Bono", "IHSS", "RAP", "Neto", "Estado",
            "Forma de pago", "Fecha de pago", "Pagado por", "Cómo se calculó la comisión"]


@router.get("", response_model=PlanillaRespuesta)
def planilla_del_mes(periodo: str = MES):
    """Cada empleado con su sueldo, comisión y descuentos del mes, y si ya se le pagó."""
    with obtener_conexion() as con:
        return RepositorioPlanilla(con).planilla(periodo)


@router.get("/pagos", response_model=list[PagoPersonalRespuesta])
def historial_de_pagos(periodo: str | None = Query(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")):
    with obtener_conexion() as con:
        return RepositorioPlanilla(con).pagos(periodo)


@router.post("/pagos", response_model=PagoPersonalRespuesta, status_code=status.HTTP_201_CREATED)
def pagar_a_un_empleado(datos: PagoPersonalEntrada, usuario: dict = Depends(solo_administrador)):
    """Registra el pago del mes y guarda su boleta en PDF."""
    with obtener_conexion() as con:
        return RepositorioPlanilla(con).pagar(datos.model_dump(), usuario["username"])


@router.get("/pagos/{pago_id}/pdf", response_class=Response)
def boleta_de_pago(pago_id: int = Path(gt=0)):
    with obtener_conexion() as con:
        return respuesta_pdf(RepositorioPlanilla(con).pdf(pago_id), f"boleta-de-pago-{pago_id}.pdf")


@router.delete("/pagos/{pago_id}", response_model=MensajeRespuesta)
def anular_pago(pago_id: int = Path(gt=0)):
    with obtener_conexion() as con:
        RepositorioPlanilla(con).anular(pago_id)
    return {"mensaje": "Pago anulado"}


@router.get("/excel", response_class=Response)
def planilla_en_excel(periodo: str = MES):
    """El historial del mes en Excel: cada empleado, pagado o pendiente, y los totales."""
    with obtener_conexion() as con:
        filas, pie = RepositorioPlanilla(con).filas_del_mes(validar_periodo(periodo))
    return respuesta_excel(hoja_xlsx(f"Planilla {periodo}", COLUMNAS, filas, pie), f"planilla-{periodo}.xlsx")


@router.get("/pdf", response_class=Response)
def planilla_en_pdf(periodo: str = MES):
    """La planilla del mes en PDF, para archivar o imprimir."""
    with obtener_conexion() as con:
        filas, pie = RepositorioPlanilla(con).filas_del_mes(validar_periodo(periodo))
    dinero = lambda valor: f"L {valor:,.2f}"  # noqa: E731
    renglones = [[f[1], f[2], dinero(f[3]), dinero(f[4] + f[5]), dinero(f[6] + f[7]), dinero(f[8]), f[9]] for f in filas]
    renglones += [[p[1], "", "", "", "", dinero(p[8]), p[9]] for p in pie]
    columnas = [("Empleado", 110), ("Puesto", 105), ("Base", 60), ("Comisión y bono", 62), ("Descuentos", 55), ("Neto", 60), ("Estado", 48)]
    contenido = listado_pdf(f"Planilla de {nombre_periodo(periodo).lower()}", "Pagos al personal", columnas, renglones)
    return respuesta_pdf(contenido, f"planilla-{periodo}.pdf")
