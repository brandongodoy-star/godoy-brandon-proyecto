from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from creditos import nivel_de

EstadoOrden = Literal["recibido", "en reparacion", "listo", "entregado"]
Categoria = Literal["estandar", "premium", "lujo"]
Calificacion = Literal["excelente", "bien", "con problemas", "rehacer"]
Rol = Literal["administrador", "recepcion", "mecanico", "auxiliar"]
Transmision = Literal["mecanica", "automatica", "semiautomatica", "electrica", "hibrida"]
TipoReporte = Literal["equipo", "repuestos", "seguridad", "otro"]


class Entrada(BaseModel):
    """Base de los datos que envía el usuario: quita los espacios al inicio y al final."""

    model_config = ConfigDict(str_strip_whitespace=True)


class MensajeRespuesta(BaseModel):
    mensaje: str


class PasswordCambiada(MensajeRespuesta):
    # Las sesiones abiertas con la contraseña vieja dejan de valer; esta es la nueva de quien la cambió
    access_token: str


# ---------- Clientes ----------
class ClienteEntrada(Entrada):
    nombre: str = Field(min_length=3, max_length=100)
    telefono: str = Field(min_length=8, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)


class ClienteRespuesta(ClienteEntrada):
    id: int


# ---------- Vehículos ----------
class VehiculoEntrada(Entrada):
    placa: str = Field(min_length=3, max_length=10)
    marca: str = Field(min_length=2, max_length=50)
    modelo: str = Field(min_length=1, max_length=50)
    anio: int = Field(ge=1950)
    cliente_id: int = Field(gt=0)
    # Clase de auto: mecánico (de cambios), automático, semiautomático, eléctrico o híbrido.
    # La gama (categoría) no se envía: se calcula sola con estos datos.
    transmision: Transmision = "mecanica"

    @field_validator("placa")
    @classmethod
    def placa_en_mayusculas(cls, valor: str) -> str:
        return valor.upper()

    @field_validator("anio")
    @classmethod
    def anio_no_futuro(cls, valor: int) -> int:
        if valor > date.today().year + 1:
            raise ValueError("El año no puede ser mayor que el del próximo año")
        return valor


class VehiculoRespuesta(VehiculoEntrada):
    id: int
    categoria: Categoria  # la gama: baja (estandar), media (premium) o de lujo


# ---------- Mecánicos ----------
class MecanicoEntrada(Entrada):
    nombre: str = Field(min_length=3, max_length=100)
    especialidad: str | None = Field(default=None, max_length=60)
    activo: bool = True
    telefono: str | None = Field(default=None, max_length=20)
    correo: str | None = Field(default=None, max_length=100, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    fecha_contratacion: date | None = None
    # Taller (sede) donde trabaja; ahí le llevan las piezas
    taller_id: int | None = Field(default=None, gt=0)
    # Solo ayudante: acompaña al líder de un proyecto pero nunca lo dirige
    solo_ayudante: bool = False

    @field_validator("fecha_contratacion")
    @classmethod
    def contratacion_no_futura(cls, valor: date | None) -> date | None:
        if valor and valor > date.today():
            raise ValueError("La fecha de contratación no puede ser futura")
        return valor


class MecanicoRespuesta(MecanicoEntrada):
    id: int
    creditos: int

    @computed_field
    @property
    def nivel(self) -> str:
        return nivel_de(self.creditos)["nombre"]


# ---------- Repuestos ----------
class RepuestoEntrada(Entrada):
    nombre: str = Field(min_length=2, max_length=100)
    precio: float = Field(gt=0)
    existencia: int = Field(default=0, ge=0)
    # Datos del proveedor: el costo por unidad y la tanda (lote) que maneja; salen solos en los pedidos
    costo: float | None = Field(default=None, gt=0)
    tanda: str | None = Field(default=None, min_length=1, max_length=40)


class RepuestoRespuesta(RepuestoEntrada):
    id: int
    codigo: str | None = None


# ---------- Órdenes de servicio ----------
class OrdenEntrada(Entrada):
    vehiculo_id: int = Field(gt=0)
    mecanico_id: int = Field(gt=0)
    fecha_ingreso: date = Field(default_factory=date.today)
    diagnostico: str | None = Field(default=None, max_length=300)
    mano_obra: float = Field(default=0, ge=0)
    # Datos relevantes que dio el cliente; también los ven los mecánicos
    indicaciones: str | None = Field(default=None, max_length=300)
    # Cuándo quiere el cliente su vehículo de vuelta; None si no lo especificó
    fecha_limite: date | None = None
    # mecanico_id es el líder del trabajo; equipo son los demás mecánicos que lo acompañan
    equipo: list[Annotated[int, Field(gt=0)]] = Field(default_factory=list, max_length=6)

    @field_validator("fecha_ingreso")
    @classmethod
    def fecha_no_futura(cls, valor: date) -> date:
        if valor > date.today():
            raise ValueError("La fecha de ingreso no puede ser futura")
        return valor

    @model_validator(mode="after")
    def limite_despues_del_ingreso(self):
        if self.fecha_limite is not None and self.fecha_limite < self.fecha_ingreso:
            raise ValueError("La fecha límite de entrega no puede ser anterior a la fecha de ingreso")
        return self


class OrdenRespuesta(OrdenEntrada):
    id: int
    estado: EstadoOrden
    calificacion: Calificacion | None = None
    fecha_entrega: date | None = None


class AvanceEntrada(Entrada):
    """Al entregar se puede calificar de una vez, pero no es obligatorio."""

    calificacion: Calificacion | None = None


class CalificacionEntrada(Entrada):
    """La calificación de recepción al líder de un trabajo terminado."""

    calificacion: Calificacion


class DetalleEntrada(Entrada):
    repuesto_id: int = Field(gt=0)
    cantidad: int = Field(gt=0)


class DetalleRespuesta(BaseModel):
    id: int
    orden_id: int
    repuesto_id: int
    repuesto: str
    cantidad: int
    precio: float
    subtotal: float


class TotalOrden(BaseModel):
    orden_id: int
    mano_obra: float
    repuestos: float
    total: float


# ---------- Cuentas ----------
def _password_segura(valor: str) -> str:
    """Contraseña nueva: al menos 8 caracteres, con letras y números."""
    if not any(c.isalpha() for c in valor) or not any(c.isdigit() for c in valor):
        raise ValueError("La contraseña debe tener letras y números")
    return valor


# Toda contraseña nueva (cuenta nueva, cambio o recuperación) pasa por aquí
PasswordNueva = Annotated[str, Field(min_length=8, max_length=72), AfterValidator(_password_segura)]


class UsuarioEntrada(Entrada):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    password: PasswordNueva
    rol: Rol
    nombre: str | None = Field(default=None, max_length=100)
    mecanico_id: int | None = Field(default=None, gt=0)
    correo: str | None = Field(default=None, max_length=100, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UsuarioRespuesta(BaseModel):
    id: int
    username: str
    rol: Rol
    nombre: str | None = None
    mecanico_id: int | None = None
    mecanico: str | None = None
    correo: str | None = None
    correo_ficha: str | None = None  # el de la ficha del mecánico, que se usa si la cuenta no tiene uno


class CorreoCuenta(Entrada):
    correo: str | None = Field(default=None, max_length=100, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class CambioPassword(Entrada):
    password_actual: str = Field(min_length=1, max_length=72)
    password_nueva: PasswordNueva


class RecuperarEntrada(Entrada):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")


class RestablecerEntrada(RecuperarEntrada):
    codigo: str = Field(pattern=r"^\d{6}$")
    password_nueva: PasswordNueva


# ---------- Área del mecánico ----------
class NotaEntrada(Entrada):
    nota: str | None = Field(default=None, max_length=300)


class AvisoEntrada(Entrada):
    mensaje: str = Field(min_length=3, max_length=300)


class Trabajo(BaseModel):
    """Una orden vista por el mecánico: sin precios ni datos de contacto del cliente."""

    id: int
    estado: EstadoOrden
    fecha_ingreso: date
    diagnostico: str | None = None
    calificacion: Calificacion | None = None
    placa: str
    marca: str
    modelo: str
    anio: int
    categoria: Categoria
    transmision: Transmision = "mecanica"
    cliente: str
    indicaciones: str | None = None
    fecha_limite: date | None = None
    lider: str
    soy_lider: bool


class RepuestoDeTrabajo(BaseModel):
    repuesto: str
    cantidad: int


class MiembroEquipo(BaseModel):
    mecanico_id: int
    nombre: str
    especialidad: str | None = None
    nivel: str
    es_lider: bool
    tarea: str | None = None
    calificacion: Calificacion | None = None


class MiembroEntrada(Entrada):
    """Lo que el líder cambia de un miembro: solo se actualizan los campos que envía."""

    tarea: str | None = Field(default=None, max_length=200)
    calificacion: Calificacion | None = None


class ReporteMiembroEntrada(Entrada):
    sobre_mecanico_id: int = Field(gt=0)
    titulo: str = Field(min_length=3, max_length=100)
    descripcion: str = Field(min_length=5, max_length=1000)


class NivelSiguiente(BaseModel):
    nombre: str
    minimo: int


class Nivel(BaseModel):
    nombre: str
    minimo: int
    categorias: list[Categoria]
    siguiente: NivelSiguiente | None = None


class MovimientoCredito(BaseModel):
    fecha: str
    puntos: int
    motivo: str
    orden_id: int | None = None


class PuntuacionRespuesta(MovimientoCredito):
    """Una línea del historial general de puntuaciones."""

    id: int
    tipo: Literal["calificacion", "ajuste", "reporte", "inicial"]
    mecanico_id: int
    mecanico: str
    placa: str | None = None
    vehiculo: str | None = None


class EstadisticasMecanico(BaseModel):
    por_empezar: int
    en_reparacion: int
    listos: int
    entregados: int
    calificaciones: dict[str, int]


class PerfilMecanico(BaseModel):
    usuario: str
    nombre: str
    especialidad: str | None = None
    telefono: str | None = None
    correo: str | None = None
    fecha_contratacion: date | None = None
    creditos: int
    # Solo ayudante: acompaña al líder pero nunca dirige un proyecto
    solo_ayudante: bool = False
    nivel: Nivel
    estadisticas: EstadisticasMecanico
    historial: list[MovimientoCredito]


# ---------- Reportes y notificaciones ----------
class ReporteEntrada(Entrada):
    tipo: TipoReporte
    titulo: str = Field(min_length=3, max_length=100)
    descripcion: str = Field(min_length=5, max_length=1000)
    orden_id: int | None = Field(default=None, gt=0)


class ReporteRespuesta(BaseModel):
    id: int
    mecanico_id: int
    mecanico: str
    orden_id: int | None = None
    tipo: TipoReporte | Literal["desempeno"]
    titulo: str
    descripcion: str
    estado: Literal["abierto", "resuelto"]
    fecha: str
    sobre_mecanico_id: int | None = None
    sobre_mecanico: str | None = None
    penalizacion: int | None = None
    comentario: str | None = None
    # Al enviarse, cada reporte guarda una copia en PDF (GET .../reportes/{id}/pdf)
    tiene_pdf: bool = False


class ResolverEntrada(Entrada):
    """Al resolver el reporte de un líder, recepción decide cuántos créditos bajarle al reportado."""

    penalizacion: int = Field(default=0, ge=0, le=100)
    comentario: str | None = Field(default=None, max_length=300)


class Novedad(BaseModel):
    """Lo que el equipo avisó durante el trabajo: problemas que surgieron, avances y la nota final."""

    tipo: Literal["listo", "avance", "reporte"]
    mensaje: str
    mecanico: str | None = None
    fecha: str


class PeticionRespuesta(BaseModel):
    id: int
    orden_id: int
    placa: str
    mecanico_id: int
    mecanico: str
    repuesto_id: int
    repuesto: str
    existencia: int
    cantidad: int
    motivo: str | None = None
    estado: Literal["pendiente", "enviada", "rechazada"]
    respuesta: str | None = None
    fecha: str
    fecha_respuesta: str | None = None
    # Cuándo confirmó el mecánico que le llegó el material, y cómo va el traslado del auxiliar
    recibida_en: str | None = None
    estado_traslado: Literal["pendiente", "aceptada", "realizada"] | None = None


class TrabajoDetalle(Trabajo):
    repuestos: list[RepuestoDeTrabajo]
    creditos: int | None = None
    equipo: list[MiembroEquipo]
    # El líder solo dirige mientras el trabajo está «recibido» o «en reparacion»
    puedo_dirigir: bool
    reportes_equipo: list[ReporteRespuesta]
    peticiones: list[PeticionRespuesta]
    novedades: list[Novedad]


class NotificacionRespuesta(BaseModel):
    id: int
    tipo: Literal["listo", "avance", "reporte"]
    mensaje: str
    orden_id: int | None = None
    mecanico_id: int | None = None
    mecanico: str | None = None
    leida: bool
    fecha: str


# ---------- Peticiones de material ----------
class PeticionEntrada(Entrada):
    repuesto_id: int = Field(gt=0)
    cantidad: int = Field(gt=0, le=50)
    motivo: str | None = Field(default=None, max_length=200)


class RechazoEntrada(Entrada):
    respuesta: str = Field(min_length=3, max_length=200)


# ---------- Mensajes de recepción a los mecánicos ----------
class MensajeEntrada(Entrada):
    mecanico_ids: list[Annotated[int, Field(gt=0)]] = Field(min_length=1, max_length=30)
    asunto: str = Field(min_length=3, max_length=100)
    texto: str = Field(min_length=3, max_length=1000)
    orden_id: int | None = Field(default=None, gt=0)


class MensajeARecepcion(Entrada):
    """Lo que un mecánico con un proyecto activo le escribe a recepción (por ejemplo, para pedir algo)."""

    asunto: str = Field(min_length=3, max_length=100)
    texto: str = Field(min_length=3, max_length=1000)
    orden_id: int | None = Field(default=None, gt=0)


class MensajeMecanico(BaseModel):
    id: int
    mecanico_id: int
    mecanico: str
    remitente: str
    asunto: str
    texto: str
    orden_id: int | None = None
    leido: bool
    fecha: str
    # «a_mecanico»: lo envió recepción · «a_recepcion»: lo envió el mecánico
    direccion: Literal["a_mecanico", "a_recepcion"]
    # Aviso de «producto enviado»: la solicitud de material y si el mecánico ya la marcó como recibida
    peticion_id: int | None = None
    recibida_en: str | None = None


class RepuestoDisponible(BaseModel):
    """Lo que el mecánico ve del almacén para pedir material: sin precios."""

    id: int
    nombre: str
    existencia: int


# ---------- Cobros ----------
MetodoPago = Literal["efectivo", "tarjeta", "transferencia"]
EstadoPago = Literal["pendiente", "parcial", "pagado"]


MarcaTarjeta = Literal["Visa", "Mastercard", "American Express", "Otra"]
CORREO = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
# Cuántos municipios tiene cada departamento de Honduras (01 Atlántida … 18 Yoro).
# La identidad y el RTN empiezan con el departamento y el municipio donde se inscribió la persona.
MUNICIPIOS_HN = {
    1: 8, 2: 10, 3: 21, 4: 23, 5: 12, 6: 16, 7: 19, 8: 28, 9: 6,
    10: 17, 11: 4, 12: 19, 13: 28, 14: 16, 15: 23, 16: 28, 17: 9, 18: 11,
}


def _lugar_valido(digitos: str) -> None:
    departamento, municipio = int(digitos[:2]), int(digitos[2:4])
    if departamento not in MUNICIPIOS_HN:
        raise ValueError(f"el departamento {digitos[:2]} no existe (va del 01 al 18)")
    if not 1 <= municipio <= MUNICIPIOS_HN[departamento]:
        raise ValueError(f"el municipio {digitos[2:4]} no existe en el departamento {digitos[:2]} "
                         f"(va del 01 al {MUNICIPIOS_HN[departamento]:02d})")


def identidad_hondurena(valor: str) -> str:
    """Identidad (DNI) hondureña: 13 dígitos, departamento-municipio, año de inscripción y correlativo.
    Se acepta con o sin guiones y se guarda como 0801-1990-12345."""
    digitos = valor.replace("-", "").replace(" ", "")
    if not digitos.isdigit() or len(digitos) != 13:
        raise ValueError("la identidad debe tener 13 números, como 0801-1990-12345")
    _lugar_valido(digitos)
    anio = int(digitos[4:8])
    if not 1900 <= anio <= date.today().year:
        raise ValueError(f"el año {anio} de la identidad no es válido (va de 1900 a {date.today().year})")
    if digitos[8:] == "00000":
        raise ValueError("los últimos 5 números de la identidad no pueden ser 00000")
    return f"{digitos[:4]}-{digitos[4:8]}-{digitos[8:]}"


def rtn_hondureno(valor: str | None) -> str | None:
    """RTN: 14 dígitos que empiezan con un departamento y municipio que existen. Se guarda sin guiones."""
    if valor is None:
        return None
    digitos = valor.replace("-", "").replace(" ", "")
    if not digitos:
        return None
    if not digitos.isdigit() or len(digitos) != 14:
        raise ValueError("el RTN debe tener 14 números, como 0801-1990-123456")
    _lugar_valido(digitos)
    return digitos


class DatosDePago(Entrada):
    """Quién paga y cómo. De la tarjeta solo se guardan la marca y los últimos 4 dígitos:
    nunca el número completo ni el código de seguridad."""

    metodo: MetodoPago
    pagador_nombres: str = Field(min_length=2, max_length=60)
    pagador_apellidos: str = Field(min_length=2, max_length=60)
    pagador_identidad: Annotated[str, AfterValidator(identidad_hondurena)] = Field(max_length=20)
    pagador_correo: str | None = Field(default=None, max_length=100, pattern=CORREO)
    tarjeta_marca: MarcaTarjeta | None = None
    tarjeta_ultimos4: str | None = Field(default=None, pattern=r"^\d{4}$")
    tarjeta_titular: str | None = Field(default=None, max_length=100)
    autorizacion: str | None = Field(default=None, max_length=20)
    banco: str | None = Field(default=None, max_length=60)
    referencia: str | None = Field(default=None, max_length=60)
    # Para la factura del SAR: el RTN del cliente si lo pide (sin él, sale «Consumidor final»)
    cliente_rtn: Annotated[str | None, AfterValidator(rtn_hondureno)] = Field(default=None, max_length=20)
    # Código de descuento: se canjea una sola vez
    codigo_descuento: str | None = Field(default=None, max_length=20)

    @field_validator("codigo_descuento", mode="before")
    @classmethod
    def codigo_en_mayusculas(cls, valor):
        return valor.strip().upper() or None if isinstance(valor, str) else valor

    @model_validator(mode="after")
    def datos_segun_el_metodo(self):
        if self.metodo == "tarjeta":
            faltan = [
                nombre
                for nombre, valor in (
                    ("la marca", self.tarjeta_marca),
                    ("los últimos 4 dígitos", self.tarjeta_ultimos4),
                    ("el número de autorización", self.autorizacion),
                )
                if not valor
            ]
            if faltan:
                raise ValueError(f"Para pagar con tarjeta falta {', '.join(faltan)}")
            self.banco = None
        elif self.metodo == "transferencia":
            if not self.banco or not self.referencia:
                raise ValueError("Para una transferencia indique el banco y el número de referencia")
            self.tarjeta_marca = self.tarjeta_ultimos4 = self.tarjeta_titular = self.autorizacion = None
        else:
            self.tarjeta_marca = self.tarjeta_ultimos4 = self.tarjeta_titular = self.autorizacion = None
            self.banco = None
        return self


class PagoEntrada(DatosDePago):
    monto: float = Field(gt=0)
    # Un anticipo se paga antes de que el trabajo esté listo
    tipo: Literal["pago", "anticipo"] = "pago"


class EntregaEntrada(Entrada):
    """Entregar el vehículo: si queda saldo, se cobra todo en ese momento."""

    pago: PagoEntrada | None = None


class VentaEntrada(DatosDePago):
    """Venta de un repuesto suelto, sin proyecto de taller."""

    repuesto_id: int = Field(gt=0)
    cantidad: int = Field(gt=0, le=100)


class DatosDePagoRespuesta(BaseModel):
    metodo: MetodoPago
    referencia: str | None = None
    pagador_nombres: str | None = None
    pagador_apellidos: str | None = None
    pagador_identidad: str | None = None
    pagador_correo: str | None = None
    tarjeta_marca: str | None = None
    tarjeta_ultimos4: str | None = None
    tarjeta_titular: str | None = None
    autorizacion: str | None = None
    banco: str | None = None
    registrado_por: str | None = None
    fecha: str


class PagoRespuesta(DatosDePagoRespuesta):
    id: int
    orden_id: int
    monto: float
    tipo: Literal["pago", "anticipo"]
    numero_factura: str | None = None  # número de la factura del SAR
    descuento: float = 0


class VentaRespuesta(DatosDePagoRespuesta):
    id: int
    repuesto_id: int
    repuesto: str
    cantidad: int
    precio_unitario: float
    total: float
    numero_factura: str | None = None
    descuento: float = 0


TipoMovimiento = Literal[
    "pago", "anticipo", "pago_anulado", "venta", "solicitud_aceptada", "repuesto_usado", "repuesto_devuelto"
]


class MovimientoRespuesta(BaseModel):
    id: int
    tipo: TipoMovimiento
    descripcion: str
    monto: float | None = None
    cantidad: int | None = None
    repuesto_id: int | None = None
    repuesto: str | None = None
    orden_id: int | None = None
    usuario: str | None = None
    fecha: str
    # Si el movimiento es un cobro, su comprobante en PDF: /pagos/{id}/pdf o /ventas/{id}/pdf
    pago_id: int | None = None
    venta_id: int | None = None


class ComprobanteRespuesta(BaseModel):
    """Un cobro (pago, anticipo o venta) con su factura en PDF y la nota del sistema."""

    tipo: Literal["pago", "anticipo", "venta"]
    id: int
    numero: str
    fecha: str
    monto: float
    metodo: str
    pagador: str | None = None
    identidad: str | None = None
    concepto: str
    orden_id: int | None = None
    cliente: str | None = None
    registrado_por: str | None = None
    nota: str
    pdf: str


class ArchivoCobrosRespuesta(BaseModel):
    """Un mes («2026-11») o un año («2026») que ya terminó y quedó archivado."""

    periodo: str
    cobros: int
    total: float
    efectivo: float
    tarjeta: float
    transferencia: float
    archivado_en: str


class CobroProyecto(BaseModel):
    id: int
    estado: EstadoOrden
    fecha_ingreso: date
    placa: str
    marca: str
    modelo: str
    cliente: str
    telefono: str
    total: float
    pagado: float
    saldo: float
    descuento: float = 0  # lo que bajó un código de descuento (el total ya lo trae restado)
    estado_pago: EstadoPago
    ultimo_pago: str | None = None  # fecha y hora del último pago o anticipo
    # Deuda: corre desde que el trabajo quedó listo. Cada mes completo sin pagar es un mes de retraso.
    fecha_listo: date | None = None
    deuda_desde: date | None = None
    dias_retraso: int = 0
    meses_retraso: int = 0


class CobroDetalle(CobroProyecto):
    pagos: list[PagoRespuesta]


class AnticipoRespuesta(PagoRespuesta):
    """Un anticipo con los datos del proyecto al que se abonó."""

    estado: EstadoOrden
    placa: str
    marca: str
    modelo: str
    categoria: Categoria
    cliente: str
    fecha_limite: date | None = None


# ---------- Puntuaciones ----------
class AjusteCreditos(Entrada):
    puntos: int = Field(ge=-100, le=100)
    motivo: str = Field(min_length=5, max_length=200)
    orden_id: int | None = Field(default=None, gt=0)

    @field_validator("puntos")
    @classmethod
    def puntos_distintos_de_cero(cls, valor: int) -> int:
        if valor == 0:
            raise ValueError("Los puntos no pueden ser 0")
        return valor


# ---------- Historial de un vehículo ----------
class ProyectoDeVehiculo(BaseModel):
    id: int
    estado: EstadoOrden
    fecha_ingreso: date
    diagnostico: str | None = None
    lider: str
    calificacion: Calificacion | None = None
    total: float
    pagado: float


# ---------- Talleres ----------
class TallerEntrada(Entrada):
    """Los talleres del edificio están todos en el mismo lugar; los de afuera llevan su dirección."""

    nombre: str = Field(min_length=3, max_length=80)
    ubicacion: Literal["edificio", "externo"] = "edificio"
    direccion: str | None = Field(default=None, min_length=5, max_length=200)
    telefono: str | None = Field(default=None, max_length=20)
    encargado: str | None = Field(default=None, max_length=100)
    horario: str | None = Field(default=None, max_length=120)
    capacidad: int | None = Field(default=None, gt=0, le=200)
    activo: bool = True

    @model_validator(mode="after")
    def direccion_solo_afuera(self):
        if self.ubicacion == "externo" and not self.direccion:
            raise ValueError("Un taller de afuera necesita su dirección")
        if self.ubicacion == "edificio":
            self.direccion = None
        return self


class TallerRespuesta(TallerEntrada):
    id: int
    mecanicos: int = 0


# ---------- Auxiliares de operaciones y traslado ----------
TipoTarea = Literal["entregar_pieza", "recibir_producto", "traer_vehiculo", "llevar_vehiculo", "otro"]
EstadoTarea = Literal["pendiente", "aceptada", "realizada"]


class TareaEntrada(Entrada):
    """Tarea que recepción le pone a los auxiliares. «entregar_pieza» la crea el sistema al aprobar
    una petición de material, por eso no se puede elegir aquí."""

    tipo: Literal["recibir_producto", "traer_vehiculo", "llevar_vehiculo", "otro"]
    titulo: str | None = Field(default=None, min_length=3, max_length=120)
    detalle: str | None = Field(default=None, max_length=500)
    taller_id: int | None = Field(default=None, gt=0)
    orden_id: int | None = Field(default=None, gt=0)
    vehiculo_id: int | None = Field(default=None, gt=0)
    repuesto_id: int | None = Field(default=None, gt=0)
    cantidad: int | None = Field(default=None, gt=0, le=1000)
    # Sin auxiliar, la tarea le aparece a todos y la toma el primero que la acepte
    asignado_a: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def datos_segun_el_tipo(self):
        if self.tipo == "recibir_producto" and (self.repuesto_id is None or self.cantidad is None):
            raise ValueError("Para recibir producto indique el repuesto y la cantidad")
        if self.tipo in ("traer_vehiculo", "llevar_vehiculo"):
            if self.vehiculo_id is None and self.orden_id is None:
                raise ValueError("Indique el vehículo (o el proyecto) que hay que mover")
            if self.taller_id is None:
                raise ValueError("Indique el taller")
        if self.tipo == "otro" and not self.titulo:
            raise ValueError("Escriba un título para la tarea")
        return self


class RealizadaEntrada(Entrada):
    nota: str | None = Field(default=None, max_length=300)


class TareaRespuesta(BaseModel):
    id: int
    tipo: TipoTarea
    titulo: str
    detalle: str | None = None
    taller_id: int | None = None
    taller: str | None = None
    taller_direccion: str | None = None
    orden_id: int | None = None
    vehiculo_id: int | None = None
    placa: str | None = None
    vehiculo: str | None = None
    repuesto_id: int | None = None
    repuesto: str | None = None
    cantidad: int | None = None
    peticion_id: int | None = None
    asignado_a: int | None = None
    auxiliar: str | None = None
    estado: EstadoTarea
    creada_por: str | None = None
    nota: str | None = None
    fecha: str
    aceptada_en: str | None = None
    realizada_en: str | None = None


class AuxiliarRespuesta(BaseModel):
    id: int
    username: str
    nombre: str | None = None
    # Si ya tiene un traslado en curso aparece como «No disponible»
    tarea_en_curso: int | None = None
    titulo_en_curso: str | None = None


class EntregaRespuesta(BaseModel):
    """Historial de material enviado a los mecánicos: quién lo llevó y cuándo lo recibieron."""

    id: int
    orden_id: int
    placa: str
    mecanico: str
    taller: str | None = None
    repuesto: str
    cantidad: int
    fecha: str
    fecha_respuesta: str | None = None
    tarea_id: int | None = None
    estado_traslado: EstadoTarea | None = None
    auxiliar: str | None = None
    entregada_en: str | None = None
    recibida_en: str | None = None


# ---------- Proveedores y pedidos de producto nuevo ----------
CORREO_OPCIONAL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
EstadoPedido = Literal["pedido", "en_camino", "recibido"]


class ProveedorEntrada(Entrada):
    nombre: str = Field(min_length=3, max_length=100)
    contacto: str | None = Field(default=None, max_length=100)
    correo: str | None = Field(default=None, max_length=100, pattern=CORREO_OPCIONAL)
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)
    productos: str | None = Field(default=None, max_length=200)
    activo: bool = True


class ProveedorRespuesta(ProveedorEntrada):
    id: int
    pedidos: int = 0
    en_camino: int = 0


class ProductoPedidoEntrada(Entrada):
    """Un producto del pedido: uno del almacén (su código sale solo) o uno nuevo (con su precio de venta).

    La tanda y el costo no se piden aquí: los pone el proveedor en su factura.
    """

    repuesto_id: int | None = Field(default=None, gt=0)
    producto: str | None = Field(default=None, min_length=2, max_length=100)
    cantidad: int = Field(gt=0, le=10000)
    precio_venta: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def nuevo_con_nombre_y_precio(self):
        if self.repuesto_id is None and (not self.producto or self.precio_venta is None):
            raise ValueError("Un producto nuevo necesita su nombre y su precio de venta")
        return self


class PedidoEntrada(Entrada):
    proveedor_id: int = Field(gt=0)
    notas: str | None = Field(default=None, max_length=300)
    productos: list[ProductoPedidoEntrada] = Field(min_length=1, max_length=30)


class FacturaProductoEntrada(Entrada):
    """Lo que dice la factura del proveedor de un producto: su tanda (lote) y su costo."""

    detalle_id: int = Field(gt=0)
    tanda: str = Field(min_length=1, max_length=40)
    costo_unitario: float = Field(gt=0, le=10_000_000)


class FacturaPedidoEntrada(Entrada):
    """La factura del proveedor: tanda y costo de cada producto. Una vez guardada ya no se cambia."""

    factura_proveedor: str | None = Field(default=None, max_length=40)
    productos: list[FacturaProductoEntrada] = Field(min_length=1, max_length=30)


class EnCaminoEntrada(Entrada):
    """El proveedor ya lo despachó: cuándo llega y, si ya vino, su factura. El transporte es cosa del proveedor."""

    factura_proveedor: str | None = Field(default=None, max_length=40)
    fecha_estimada: date | None = None
    productos: list[FacturaProductoEntrada] | None = Field(default=None, max_length=30)


class DanoEntrada(Entrada):
    detalle_id: int = Field(gt=0)
    cantidad: int = Field(gt=0, le=10000)
    descripcion: str = Field(min_length=5, max_length=500)


class ProductoPedidoRespuesta(BaseModel):
    id: int
    repuesto_id: int | None = None
    producto: str
    codigo: str
    tanda: str | None = None
    cantidad: int
    costo_unitario: float | None = None
    precio_venta: float | None = None
    total: float | None = None  # cantidad × costo, cuando ya está la factura
    danados: int = 0


class DanoRespuesta(BaseModel):
    id: int
    numero: str
    pedido_id: int
    detalle_id: int
    producto: str
    codigo: str
    tanda: str | None = None
    cantidad: int
    descripcion: str
    reportado_por: str | None = None
    fecha: str


class PedidoRespuesta(BaseModel):
    id: int
    codigo: str
    proveedor_id: int
    proveedor: str
    proveedor_correo: str | None = None
    estado: EstadoPedido
    notas: str | None = None
    creado_por: str | None = None
    creado_por_nombre: str | None = None
    fecha: str
    factura_proveedor: str | None = None
    factura_en: str | None = None
    fecha_envio: str | None = None
    fecha_estimada: str | None = None
    recibido_por: str | None = None
    fecha_recibido: str | None = None
    pagado: bool = False
    pagado_por: str | None = None
    fecha_pago: str | None = None
    metodo_pago: MetodoPago | None = None
    total: float
    productos: list[ProductoPedidoRespuesta]
    danos: list[DanoRespuesta]


class CorreoRespuesta(BaseModel):
    """Mensaje listo para el proveedor; `enlace` es un mailto: que lo abre en el programa de correo."""

    para: str | None = None
    copia: str | None = None
    asunto: str
    cuerpo: str
    enlace: str


# ---------- Cierre de caja ----------
class CierreEntrada(Entrada):
    fecha: date | None = None  # sin fecha se cierra el día de hoy
    efectivo_contado: float = Field(ge=0)
    notas: str | None = Field(default=None, max_length=300)


class CierreRespuesta(BaseModel):
    id: int
    fecha: str
    cobros: int
    total: float
    efectivo: float
    tarjeta: float
    transferencia: float
    efectivo_contado: float
    diferencia: float
    notas: str | None = None
    cerrado_por: str | None = None
    cerrado_en: str


class ResumenCaja(BaseModel):
    """Lo cobrado en un día, por forma de pago, y si la caja ya se cerró."""

    fecha: str
    cerrada: bool
    cierre: CierreRespuesta | None = None
    cobros: int
    total: float
    efectivo: float
    tarjeta: float
    transferencia: float
    detalle: list[ComprobanteRespuesta]


# ---------- Ayudantes: reportes, avisos y mensajes ----------
class AvisoAuxiliarEntrada(Entrada):
    tipo: Literal["reporte", "aviso"]
    titulo: str = Field(min_length=3, max_length=100)
    descripcion: str = Field(min_length=5, max_length=1000)
    tarea_id: int | None = Field(default=None, gt=0)
    pedido_id: int | None = Field(default=None, gt=0)


class AvisoAuxiliarRespuesta(BaseModel):
    id: int
    usuario_id: int | None = None
    autor: str
    tipo: Literal["reporte", "aviso"]
    titulo: str
    descripcion: str
    tarea_id: int | None = None
    pedido_id: int | None = None
    estado: Literal["abierto", "visto"]
    fecha: str


class MensajeAAuxiliares(Entrada):
    usuario_ids: list[Annotated[int, Field(gt=0)]] = Field(min_length=1, max_length=20)
    asunto: str = Field(min_length=3, max_length=100)
    texto: str = Field(min_length=3, max_length=1000)
    tarea_id: int | None = Field(default=None, gt=0)


class MensajeDeAuxiliar(Entrada):
    asunto: str = Field(min_length=3, max_length=100)
    texto: str = Field(min_length=3, max_length=1000)
    tarea_id: int | None = Field(default=None, gt=0)


class MensajeAuxiliarRespuesta(BaseModel):
    id: int
    usuario_id: int
    auxiliar: str
    remitente: str
    direccion: Literal["a_auxiliar", "a_recepcion"]
    asunto: str
    texto: str
    tarea_id: int | None = None
    leido: bool
    fecha: str


# ---------- Asistente virtual ----------
class PreguntaAsistente(BaseModel):
    pregunta: str = Field(max_length=300)


class AccionAsistente(BaseModel):
    texto: str
    vista: str


class RespuestaAsistente(BaseModel):
    texto: str
    lineas: list[str] = []
    acciones: list[AccionAsistente] = []
    sugerencias: list[str] = []


# ---------- Planilla (pagos al personal) ----------
class PagoPersonalEntrada(Entrada):
    periodo: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    # «mecanico»: empleado_id es la ficha del mecánico · «usuario»: la cuenta (administración, recepción o auxiliar)
    tipo: Literal["mecanico", "usuario"]
    empleado_id: int = Field(gt=0)
    metodo: Literal["efectivo", "transferencia", "cheque"]
    referencia: str | None = Field(default=None, max_length=60)
    bono: float = Field(default=0, ge=0, le=100000)
    nota: str | None = Field(default=None, max_length=300)


class PagoPersonalRespuesta(BaseModel):
    id: int
    numero: str
    periodo: str
    tipo: Literal["mecanico", "usuario"]
    empleado_id: int | None = None
    empleado: str
    puesto: str
    sueldo_base: float
    comision: float
    detalle_comision: str | None = None
    bono: float
    ihss: float
    rap: float
    total: float
    metodo: str
    referencia: str | None = None
    nota: str | None = None
    pagado_por: str | None = None
    fecha: str


class EmpleadoPlanilla(BaseModel):
    tipo: Literal["mecanico", "usuario"]
    empleado_id: int
    nombre: str
    rango: Literal["administracion", "recepcion", "auxiliar", "mecanico", "ayudante"]
    puesto: str
    sueldo_base: float
    comision: float
    detalle_comision: str
    bono: float
    ihss: float
    rap: float
    total: float
    pago: PagoPersonalRespuesta | None = None


class PlanillaRespuesta(BaseModel):
    periodo: str
    nombre: str
    empleados: list[EmpleadoPlanilla]
    pagados: int
    pendientes: int
    total_pagado: float
    total_pendiente: float
    tasas: dict


# ---------- Facturación del SAR y códigos de descuento ----------
class TalonarioEntrada(Entrada):
    """Un CAI que autorizó el SAR, con su rango de números y la fecha límite de emisión."""

    cai: str = Field(min_length=37, max_length=37)
    establecimiento: str = Field(default="000", pattern=r"^\d{3}$")
    punto_emision: str = Field(default="001", pattern=r"^\d{3}$")
    tipo_documento: str = Field(default="01", pattern=r"^\d{2}$")
    rango_inicial: int = Field(ge=1, le=99999999)
    rango_final: int = Field(ge=1, le=99999999)
    fecha_autorizacion: date
    fecha_limite: date

    def model_dump(self, **kwargs):
        datos = super().model_dump(**kwargs)
        return {**datos, "fecha_autorizacion": self.fecha_autorizacion.isoformat(), "fecha_limite": self.fecha_limite.isoformat()}


class TalonarioRespuesta(BaseModel):
    id: int
    cai: str
    establecimiento: str
    punto_emision: str
    tipo_documento: str
    rango_inicial: int
    rango_final: int
    siguiente: int
    desde: str
    hasta: str
    restantes: int
    emitidas: int
    fecha_autorizacion: str
    fecha_limite: str
    vencido: bool
    agotado: bool
    dias_para_vencer: int
    activo: bool
    registrado_por: str | None = None
    fecha: str


class FacturaRespuesta(BaseModel):
    id: int
    numero: str
    cai: str
    fecha: str
    cliente_nombre: str
    cliente_rtn: str | None = None
    descripcion: str
    subtotal: float
    descuento: float
    exento: float
    gravado_15: float
    isv_15: float
    total: float
    total_letras: str
    codigo_descuento: str | None = None
    pago_id: int | None = None
    venta_id: int | None = None
    orden_id: int | None = None
    anulada: bool
    motivo_anulacion: str | None = None
    pdf: str | None = None


class ResumenFacturacion(BaseModel):
    emisor: dict[str, str]
    tasa_isv: float
    talonario: TalonarioRespuesta | None = None
    talonarios: list[TalonarioRespuesta]
    mes: dict[str, float]


class CodigoEntrada(Entrada):
    codigo: str = Field(min_length=4, max_length=20, pattern=r"^[A-Za-z0-9-]+$")
    descripcion: str | None = Field(default=None, max_length=120)
    tipo: Literal["porcentaje", "monto"]
    valor: float = Field(gt=0, le=100000)
    vence: date | None = None

    def model_dump(self, **kwargs):
        datos = super().model_dump(**kwargs)
        return {**datos, "vence": self.vence.isoformat() if self.vence else None}


class CodigoRespuesta(BaseModel):
    id: int
    codigo: str
    descripcion: str | None = None
    tipo: Literal["porcentaje", "monto"]
    valor: float
    texto_valor: str
    vence: str | None = None
    estado: Literal["disponible", "usado", "vencido"]
    creado_por: str | None = None
    creado_en: str
    usado_en: str | None = None
    usado_por: str | None = None
    orden_id: int | None = None
    pago_id: int | None = None
    venta_id: int | None = None
    monto_descontado: float | None = None
    factura: str | None = None


class CodigoVerificado(CodigoRespuesta):
    # Si se mandó el monto a cobrar: cuánto descontaría el código y cuánto quedaría
    descuento: float | None = None
    queda: float | None = None
