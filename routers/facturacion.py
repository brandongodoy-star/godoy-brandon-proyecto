from fastapi import APIRouter, Depends, Query, status

from database import obtener_conexion
from facturacion import RepositorioDescuento, RepositorioFacturacion
from modelos import (
    CodigoEntrada,
    CodigoRespuesta,
    CodigoVerificado,
    FacturaRespuesta,
    MensajeRespuesta,
    ResumenFacturacion,
    TalonarioEntrada,
    TalonarioRespuesta,
)
from seguridad import solo_administrador, solo_personal

router = APIRouter(tags=["Facturación SAR y códigos de descuento"])


@router.get("/facturacion", response_model=ResumenFacturacion, dependencies=[Depends(solo_administrador)])
def resumen_de_facturacion():
    """Datos del emisor, talonario (CAI) vigente con su rango y lo facturado en el mes."""
    with obtener_conexion() as con:
        return RepositorioFacturacion(con).resumen()


@router.get("/facturacion/facturas", response_model=list[FacturaRespuesta], dependencies=[Depends(solo_personal)])
def facturas_emitidas():
    """Todas las facturas del SAR, de la más reciente a la más vieja (las anuladas quedan marcadas)."""
    with obtener_conexion() as con:
        return RepositorioFacturacion(con).listar()


@router.post("/facturacion/talonarios", response_model=TalonarioRespuesta, status_code=status.HTTP_201_CREATED)
def registrar_talonario(datos: TalonarioEntrada, usuario: dict = Depends(solo_administrador)):
    """Registra el CAI nuevo que autorizó el SAR; desde ese momento se factura con él."""
    with obtener_conexion() as con:
        return RepositorioFacturacion(con).registrar_talonario(datos.model_dump(), usuario["username"])


@router.get("/descuentos", response_model=list[CodigoRespuesta], dependencies=[Depends(solo_administrador)])
def listar_codigos():
    with obtener_conexion() as con:
        return RepositorioDescuento(con).listar()


@router.get("/descuentos/verificar", response_model=CodigoVerificado, dependencies=[Depends(solo_personal)])
def verificar_codigo(
    codigo: str = Query(min_length=1, max_length=20),
    base: float | None = Query(default=None, gt=0),
    tope: float | None = Query(default=None, gt=0),
):
    """Dice si el código sirve. Si ya se usó, venció o no existe, responde con un error que explica por qué.
    Con `base` (lo que se cobra) calcula cuánto descontaría, sin pasar de `tope` (el saldo)."""
    with obtener_conexion() as con:
        repositorio = RepositorioDescuento(con)
        c = repositorio.verificar(codigo)
        if base is not None:
            limite = tope if tope is not None else base
            c["descuento"] = repositorio.calcular(c, base, limite)
            c["queda"] = round(limite - c["descuento"], 2)
        return c


@router.post("/descuentos", response_model=CodigoRespuesta, status_code=status.HTTP_201_CREATED)
def crear_codigo(datos: CodigoEntrada, usuario: dict = Depends(solo_administrador)):
    with obtener_conexion() as con:
        return RepositorioDescuento(con).crear(datos.model_dump(), usuario["username"])


@router.delete("/descuentos/{codigo_id}", response_model=MensajeRespuesta, dependencies=[Depends(solo_administrador)])
def borrar_codigo(codigo_id: int):
    with obtener_conexion() as con:
        RepositorioDescuento(con).eliminar(codigo_id)
    return {"mensaje": "Código borrado"}
