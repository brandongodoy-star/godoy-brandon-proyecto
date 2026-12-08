import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

from configuracion import NOMBRE_TALLER
from database import inicializar_bd
from proteccion import HOSTS, PRODUCCION, poner_encabezados, revisar_antes_de_publicar
from routers import (
    asistente,
    auth,
    ayudantes,
    caja,
    clientes,
    cobros,
    facturacion,
    mecanico,
    mecanicos,
    mensajes,
    movimientos,
    notificaciones,
    ordenes,
    peticiones,
    planilla,
    proveedores,
    reportes,
    repuestos,
    talleres,
    tareas,
    usuarios,
    vehiculos,
)
from seguridad import crear_cuentas_iniciales


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    inicializar_bd()
    crear_cuentas_iniciales()
    revisar_antes_de_publicar()
    yield


app = FastAPI(
    title=f"API {NOMBRE_TALLER}",
    description="Órdenes de reparación de vehículos, repuestos y mecánicos.",
    version="1.0.0",
    lifespan=ciclo_de_vida,
    # En producción la documentación de la API no queda a la vista de cualquiera
    docs_url=None if PRODUCCION else "/docs",
    redoc_url=None if PRODUCCION else "/redoc",
    openapi_url=None if PRODUCCION else "/openapi.json",
)
if HOSTS:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=HOSTS)

app.include_router(auth.router)
app.include_router(asistente.router)
app.include_router(usuarios.router)
app.include_router(mecanico.router)
app.include_router(notificaciones.router)
app.include_router(reportes.router)
app.include_router(peticiones.router)
app.include_router(cobros.router)
app.include_router(mensajes.router)
app.include_router(movimientos.router)
app.include_router(talleres.router)
app.include_router(proveedores.router)
app.include_router(caja.router)
app.include_router(planilla.router)
app.include_router(facturacion.router)
app.include_router(ayudantes.router)
app.include_router(tareas.router)
app.include_router(tareas.router_auxiliar)
app.include_router(clientes.router)
app.include_router(vehiculos.router)
app.include_router(mecanicos.router)
app.include_router(repuestos.router)
app.include_router(ordenes.router)


@app.middleware("http")
async def encabezados_de_seguridad(request: Request, call_next):
    """Encabezados de seguridad en cada respuesta; la interfaz se revisa siempre por si cambió."""
    respuesta = await call_next(request)
    poner_encabezados(request, respuesta)
    return respuesta


@app.exception_handler(sqlite3.IntegrityError)
def manejar_integridad(request: Request, error: sqlite3.IntegrityError):
    if "UNIQUE" in str(error):
        return JSONResponse(
            status_code=409,
            content={"detail": "Ya existe un registro con ese valor (por ejemplo, la placa)"},
        )
    if request.method == "DELETE":
        mensaje = "No se puede eliminar: hay otros registros que dependen de este"
    else:
        mensaje = "Datos inválidos: verifique que los registros relacionados existan"
    return JSONResponse(status_code=400, content={"detail": mensaje})


@app.exception_handler(RequestValidationError)
def manejar_validacion(request: Request, error: RequestValidationError):
    errores = [
        f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in error.errors()
    ]
    return JSONResponse(status_code=400, content={"detail": errores})


# La interfaz web se sirve en la raíz. Va al final para no tapar las rutas de la API.
CARPETA_FRONTEND = Path(__file__).resolve().parent / "frontend"
app.mount("/", StaticFiles(directory=CARPETA_FRONTEND, html=True), name="frontend")
