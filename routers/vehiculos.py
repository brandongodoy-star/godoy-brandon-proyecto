from datetime import date

from fastapi import APIRouter, Depends, status

from database import obtener_conexion
from gamas import clasificar
from modelos import MensajeRespuesta, ProyectoDeVehiculo, VehiculoEntrada, VehiculoRespuesta
from repositorios import RepositorioVehiculo
from seguridad import solo_administrador, solo_personal

router = APIRouter(
    prefix="/vehiculos", tags=["Vehículos"], dependencies=[Depends(solo_personal)]
)


@router.get("", response_model=list[VehiculoRespuesta])
def listar_vehiculos(cliente_id: int | None = None):
    with obtener_conexion() as con:
        return RepositorioVehiculo(con).obtener_todos(cliente_id=cliente_id)


@router.get("/gama")
def calcular_gama(marca: str = "", modelo: str = "", anio: int = 0, transmision: str = "mecanica"):
    """Gama que tendría un auto con esos datos, para mostrarla mientras se llena el formulario."""
    return clasificar(marca, modelo, anio or date.today().year, transmision)


@router.get("/{vehiculo_id}", response_model=VehiculoRespuesta)
def obtener_vehiculo(vehiculo_id: int):
    with obtener_conexion() as con:
        return RepositorioVehiculo(con).obtener_por_id(vehiculo_id)


@router.get("/{vehiculo_id}/historial", response_model=list[ProyectoDeVehiculo])
def historial_del_vehiculo(vehiculo_id: int):
    with obtener_conexion() as con:
        return RepositorioVehiculo(con).historial(vehiculo_id)


@router.post("", response_model=VehiculoRespuesta, status_code=status.HTTP_201_CREATED)
def crear_vehiculo(datos: VehiculoEntrada):
    with obtener_conexion() as con:
        return RepositorioVehiculo(con).crear(datos.model_dump(mode="json"))


# Editar y eliminar es solo de la administración: recepción puede ver y crear
@router.put("/{vehiculo_id}", response_model=VehiculoRespuesta, dependencies=[Depends(solo_administrador)])
def actualizar_vehiculo(vehiculo_id: int, datos: VehiculoEntrada):
    with obtener_conexion() as con:
        return RepositorioVehiculo(con).actualizar(vehiculo_id, datos.model_dump(mode="json"))


@router.delete("/{vehiculo_id}", response_model=MensajeRespuesta, dependencies=[Depends(solo_administrador)])
def eliminar_vehiculo(vehiculo_id: int):
    with obtener_conexion() as con:
        RepositorioVehiculo(con).eliminar(vehiculo_id)
    return {"mensaje": "Vehículo eliminado"}
