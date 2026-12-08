import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from database import CARPETA, obtener_conexion

RUTA_CLAVE = os.getenv("TALLER_ARCHIVO_CLAVE", os.path.join(CARPETA, ".clave_secreta"))


def cargar_clave_secreta() -> str:
    """Usa TALLER_CLAVE_SECRETA si existe. Si no, una clave al azar guardada en .clave_secreta.

    El archivo se crea la primera vez y Git lo ignora, así la clave nunca queda en el repositorio.
    """
    clave = os.getenv("TALLER_CLAVE_SECRETA")
    if clave:
        return clave
    if os.path.exists(RUTA_CLAVE):
        with open(RUTA_CLAVE, encoding="utf-8") as archivo:
            clave = archivo.read().strip()
        if clave:
            return clave
    clave = secrets.token_hex(32)
    with open(RUTA_CLAVE, "w", encoding="utf-8") as archivo:
        archivo.write(clave)
    return clave


CLAVE_SECRETA = cargar_clave_secreta()

ALGORITMO = "HS256"
MINUTOS_EXPIRACION = 60
ITERACIONES = 200_000

oauth2_esquema = OAuth2PasswordBearer(tokenUrl="/auth/login")

ROLES = ("administrador", "recepcion", "mecanico", "auxiliar")

# Cuentas que entrega la empresa. Se crean al arrancar si todavía no hay ninguna cuenta
# de ese rol. Cambie las contraseñas después de entrar por primera vez.
CUENTAS_INICIALES = (
    {"username": "admin", "password": "Admin2026!", "rol": "administrador", "nombre": "Administración"},
    {"username": "recepcion", "password": "Recepcion2026!", "rol": "recepcion", "nombre": "Recepción"},
    {"username": "mecanico", "password": "Mecanico2026!", "rol": "mecanico"},
    {"username": "auxiliar", "password": "Auxiliar2026!", "rol": "auxiliar", "nombre": "Auxiliar de Operaciones"},
)


# ---------- Contraseñas ----------
def encriptar_password(password: str) -> str:
    """Devuelve 'pbkdf2_sha256$iteraciones$sal$hash' para guardar en la tabla usuarios."""
    sal = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(sal), ITERACIONES)
    return f"pbkdf2_sha256${ITERACIONES}${sal}${digest.hex()}"


def verificar_password(password: str, password_hash: str) -> bool:
    try:
        _, iteraciones, sal, esperado = password_hash.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(sal), int(iteraciones)
        )
    except ValueError:
        return False
    return hmac.compare_digest(digest.hex(), esperado)


# ---------- Usuarios en la base ----------
def buscar_usuario(username: str):
    """Devuelve el usuario como diccionario o None si no existe."""
    with obtener_conexion() as con:
        fila = con.execute(
            "SELECT id, username, password_hash, rol, nombre, mecanico_id FROM usuarios WHERE username = ?",
            (username,),
        ).fetchone()
    return dict(fila) if fila else None


def registrar_usuario(
    username: str, password: str, rol: str, nombre: str | None = None, mecanico_id: int | None = None,
    correo: str | None = None,
) -> dict:
    """Crea una cuenta. Las de mecánico deben quedar vinculadas a una ficha de mecánico libre."""
    if buscar_usuario(username):
        raise HTTPException(status_code=400, detail="El nombre de usuario ya está registrado")
    if rol == "mecanico":
        if mecanico_id is None:
            raise HTTPException(status_code=400, detail="Una cuenta de mecánico necesita su ficha de mecánico")
    else:
        mecanico_id = None
    with obtener_conexion() as con:
        if mecanico_id is not None:
            if not con.execute("SELECT 1 FROM mecanicos WHERE id = ?", (mecanico_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Mecánico no encontrado")
            if con.execute("SELECT 1 FROM usuarios WHERE mecanico_id = ?", (mecanico_id,)).fetchone():
                raise HTTPException(status_code=400, detail="Ese mecánico ya tiene una cuenta")
        cursor = con.execute(
            "INSERT INTO usuarios (username, password_hash, rol, nombre, mecanico_id, correo) VALUES (?, ?, ?, ?, ?, ?)",
            (username, encriptar_password(password), rol, nombre, mecanico_id, correo),
        )
        nuevo_id = cursor.lastrowid
    return {"id": nuevo_id, "username": username, "rol": rol, "nombre": nombre, "mecanico_id": mecanico_id, "correo": correo}


def crear_cuentas_iniciales() -> None:
    """Crea las cuentas de CUENTAS_INICIALES para los roles que todavía no tienen ninguna."""
    with obtener_conexion() as con:
        roles_con_cuenta = {fila["rol"] for fila in con.execute("SELECT DISTINCT rol FROM usuarios")}
        # La cuenta de mecánico de prueba se vincula al primer mecánico activo sin cuenta
        libre = con.execute(
            """
            SELECT id FROM mecanicos m
            WHERE activo = 1 AND NOT EXISTS (SELECT 1 FROM usuarios u WHERE u.mecanico_id = m.id)
            ORDER BY id LIMIT 1
            """
        ).fetchone()
    for cuenta in CUENTAS_INICIALES:
        if cuenta["rol"] in roles_con_cuenta or buscar_usuario(cuenta["username"]):
            continue
        if cuenta["rol"] == "mecanico":
            if libre is None:
                continue
            registrar_usuario(**cuenta, mecanico_id=libre["id"])
        else:
            registrar_usuario(**cuenta)


def cambiar_password(usuario_id: int, actual: str, nueva: str) -> None:
    with obtener_conexion() as con:
        fila = con.execute("SELECT password_hash FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        if fila is None or not verificar_password(actual, fila["password_hash"]):
            raise HTTPException(status_code=400, detail="La contraseña actual no es correcta")
        con.execute(
            "UPDATE usuarios SET password_hash = ? WHERE id = ?", (encriptar_password(nueva), usuario_id)
        )


# ---------- Recuperar la contraseña ----------
MINUTOS_CODIGO = 15
INTENTOS_CODIGO = 5
SEGUNDOS_ENTRE_CODIGOS = 60
CODIGO_INVALIDO = "El código no es correcto o ya venció. Pida uno nuevo."


def _cifrar_codigo(usuario_id: int, codigo: str) -> str:
    return hmac.new(CLAVE_SECRETA.encode(), f"{usuario_id}:{codigo}".encode(), hashlib.sha256).hexdigest()


def _ahora() -> datetime:
    return datetime.now().replace(microsecond=0)


def pedir_codigo(username: str) -> dict | None:
    """Crea un código de 6 dígitos para la cuenta y devuelve a quién mandarlo.

    Devuelve None si la cuenta no existe, no tiene correo o acaba de pedir uno: quien pregunta
    recibe siempre la misma respuesta, así no se puede averiguar qué cuentas existen.
    """
    with obtener_conexion() as con:
        cuenta = con.execute(
            """
            SELECT u.id, u.username, u.nombre, COALESCE(NULLIF(u.correo, ''), m.correo) AS correo, m.nombre AS mecanico
            FROM usuarios u LEFT JOIN mecanicos m ON m.id = u.mecanico_id WHERE u.username = ?
            """,
            (username,),
        ).fetchone()
        if cuenta is None or not cuenta["correo"]:
            return None
        ultimo = con.execute("SELECT MAX(creada) FROM recuperaciones WHERE usuario_id = ?", (cuenta["id"],)).fetchone()[0]
        if ultimo and _ahora() - datetime.fromisoformat(ultimo) < timedelta(seconds=SEGUNDOS_ENTRE_CODIGOS):
            return None
        codigo = f"{secrets.randbelow(1_000_000):06d}"
        con.execute("UPDATE recuperaciones SET usada = 1 WHERE usuario_id = ? AND usada = 0", (cuenta["id"],))
        con.execute(
            "INSERT INTO recuperaciones (usuario_id, codigo_hash, expira, creada) VALUES (?, ?, ?, ?)",
            (cuenta["id"], _cifrar_codigo(cuenta["id"], codigo),
             (_ahora() + timedelta(minutes=MINUTOS_CODIGO)).isoformat(" "), _ahora().isoformat(" ")),
        )
    return {"correo": cuenta["correo"], "nombre": cuenta["mecanico"] or cuenta["nombre"] or cuenta["username"],
            "username": cuenta["username"], "codigo": codigo}


def restablecer_password(username: str, codigo: str, nueva: str) -> None:
    """Cambia la contraseña si el código es el último que se pidió, no ha vencido y no se ha usado."""
    error = HTTPException(status_code=400, detail=CODIGO_INVALIDO)
    with obtener_conexion() as con:
        fila = con.execute(
            """
            SELECT r.id, r.usuario_id, r.codigo_hash, r.intentos FROM recuperaciones r
            JOIN usuarios u ON u.id = r.usuario_id
            WHERE u.username = ? AND r.usada = 0 AND r.expira > ? ORDER BY r.id DESC LIMIT 1
            """,
            (username, _ahora().isoformat(" ")),
        ).fetchone()
        if fila is None:
            raise error
        if not hmac.compare_digest(fila["codigo_hash"], _cifrar_codigo(fila["usuario_id"], codigo)):
            # Con varios intentos fallidos el código deja de servir
            con.execute(
                "UPDATE recuperaciones SET intentos = intentos + 1, usada = (intentos + 1 >= ?) WHERE id = ?",
                (INTENTOS_CODIGO, fila["id"]),
            )
            con.commit()
            raise error
        con.execute("UPDATE usuarios SET password_hash = ? WHERE id = ?", (encriptar_password(nueva), fila["usuario_id"]))
        con.execute("UPDATE recuperaciones SET usada = 1 WHERE usuario_id = ?", (fila["usuario_id"],))


# Hash de una contraseña al azar: se compara contra él cuando la cuenta no existe, para que
# la respuesta tarde lo mismo y no delate qué nombres de usuario hay
_HASH_FALSO = encriptar_password(secrets.token_hex(16))


def autenticar(username: str, password: str):
    """Devuelve el usuario si la contraseña coincide; si no, None."""
    usuario = buscar_usuario(username)
    if usuario is None:
        verificar_password(password, _HASH_FALSO)
        return None
    if not verificar_password(password, usuario["password_hash"]):
        return None
    return usuario


# ---------- Bloqueo por intentos fallidos ----------
MAX_INTENTOS = 5  # fallos seguidos con la misma cuenta
MAX_INTENTOS_IP = 30  # fallos desde la misma dirección, con cualquier cuenta
MINUTOS_BLOQUEO = 15


def revisar_bloqueo(username: str, ip: str) -> None:
    """Si hubo demasiados fallos en los últimos minutos, no deja ni intentar (aunque la contraseña sea buena)."""
    desde = f"-{MINUTOS_BLOQUEO} minutes"
    with obtener_conexion() as con:
        por_cuenta = con.execute(
            "SELECT COUNT(*), MIN(fecha) FROM intentos_acceso WHERE username = ? AND fecha >= datetime('now', 'localtime', ?)",
            (username.lower(), desde),
        ).fetchone()
        por_ip = con.execute(
            "SELECT COUNT(*) FROM intentos_acceso WHERE ip = ? AND fecha >= datetime('now', 'localtime', ?)", (ip, desde)
        ).fetchone()[0]
    if por_cuenta[0] >= MAX_INTENTOS or por_ip >= MAX_INTENTOS_IP:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Demasiados intentos fallidos. Por seguridad, espere {MINUTOS_BLOQUEO} minutos y vuelva a intentar.",
            headers={"Retry-After": str(MINUTOS_BLOQUEO * 60)},
        )


def anotar_fallo(username: str, ip: str) -> None:
    with obtener_conexion() as con:
        con.execute("INSERT INTO intentos_acceso (username, ip) VALUES (?, ?)", (username.lower()[:60], ip))
        # Lo viejo ya no sirve para nada
        con.execute("DELETE FROM intentos_acceso WHERE fecha < datetime('now', 'localtime', '-1 day')")


def limpiar_fallos(username: str) -> None:
    with obtener_conexion() as con:
        con.execute("DELETE FROM intentos_acceso WHERE username = ?", (username.lower(),))


# ---------- Token JWT ----------
def huella_password(password_hash: str) -> str:
    """Huella corta de la contraseña guardada: si la contraseña cambia, la huella también."""
    return hmac.new(CLAVE_SECRETA.encode(), password_hash.encode(), hashlib.sha256).hexdigest()[:16]


def crear_token(username: str) -> str:
    usuario = buscar_usuario(username)
    if usuario is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos")
    ahora = datetime.now(timezone.utc)
    datos = {"sub": username, "iat": ahora, "exp": ahora + timedelta(minutes=MINUTOS_EXPIRACION),
             "pv": huella_password(usuario["password_hash"])}
    return jwt.encode(datos, CLAVE_SECRETA, algorithm=ALGORITMO)


def obtener_usuario_actual(token: str = Depends(oauth2_esquema)) -> dict:
    """Dependencia que protege los endpoints: exige un token válido y vigente."""
    no_autorizado = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        datos = jwt.decode(
            token, CLAVE_SECRETA, algorithms=[ALGORITMO], options={"require": ["exp", "sub", "pv"]}
        )
    except jwt.PyJWTError:
        raise no_autorizado
    usuario = buscar_usuario(datos["sub"])
    # Si la contraseña cambió después de iniciar sesión, esa sesión ya no vale
    if usuario is None or not hmac.compare_digest(datos["pv"], huella_password(usuario["password_hash"])):
        raise no_autorizado
    usuario.pop("password_hash")
    return usuario


def requiere_rol(*roles: str):
    """Dependencia que solo deja pasar a las cuentas con alguno de esos roles."""

    def verificar(usuario: dict = Depends(obtener_usuario_actual)) -> dict:
        if usuario["rol"] not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Su cuenta no tiene permiso para esta sección",
            )
        return usuario

    return verificar


# Administración y recepción manejan el taller; el mecánico solo entra a su área
solo_personal = requiere_rol("administrador", "recepcion")
solo_administrador = requiere_rol("administrador")
solo_mecanico = requiere_rol("mecanico")
# Auxiliar de operaciones y traslado: lleva piezas, recibe producto nuevo y mueve los vehículos
solo_auxiliar = requiere_rol("auxiliar")
