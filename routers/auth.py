from html import escape

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from configuracion import NOMBRE_TALLER
from correo import enviar_correo
from modelos import CambioPassword, MensajeRespuesta, PasswordCambiada, RecuperarEntrada, RestablecerEntrada
from seguridad import (
    MINUTOS_CODIGO,
    anotar_fallo,
    autenticar,
    cambiar_password,
    crear_token,
    limpiar_fallos,
    obtener_usuario_actual,
    pedir_codigo,
    restablecer_password,
    revisar_bloqueo,
)

# No hay registro público: las cuentas las crea la administración en /usuarios
router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login")
def login(request: Request, formulario: OAuth2PasswordRequestForm = Depends()):
    ip = request.client.host if request.client else "desconocida"
    revisar_bloqueo(formulario.username, ip)
    usuario = autenticar(formulario.username, formulario.password)
    if usuario is None:
        anotar_fallo(formulario.username, ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    limpiar_fallos(formulario.username)
    return {
        "access_token": crear_token(usuario["username"]),
        "token_type": "bearer",
        "rol": usuario["rol"],
    }


@router.get("/yo")
def usuario_actual(usuario: dict = Depends(obtener_usuario_actual)):
    return usuario


@router.post("/cambiar-password", response_model=PasswordCambiada)
def cambiar_mi_password(datos: CambioPassword, usuario: dict = Depends(obtener_usuario_actual)):
    """Cambia la contraseña y cierra las demás sesiones abiertas: esta recibe un token nuevo."""
    cambiar_password(usuario["id"], datos.password_actual, datos.password_nueva)
    return {"mensaje": "Contraseña actualizada", "access_token": crear_token(usuario["username"])}


def correo_con_codigo(datos: dict) -> None:
    """Manda el código al correo de la cuenta (corre después de responder, para no hacer esperar)."""
    asunto = f"{datos['codigo']} es su código para cambiar la contraseña · {NOMBRE_TALLER}"
    texto = (
        f"Hola, {datos['nombre']}:\n\n"
        f"Alguien pidió cambiar la contraseña de la cuenta «{datos['username']}» en {NOMBRE_TALLER}.\n\n"
        f"Su código es: {datos['codigo']}\n\n"
        f"Escríbalo en la pantalla de acceso junto con su contraseña nueva. Vence en {MINUTOS_CODIGO} minutos.\n"
        "Si usted no lo pidió, ignore este mensaje: su contraseña no cambia.\n"
    )
    html = f"""<div style="font-family:Segoe UI,Arial,sans-serif;max-width:460px;margin:auto;padding:28px;border-radius:16px;background:#0f0e17;color:#f1eff8">
  <p style="margin:0 0 4px;color:#ff922b;font-weight:700">{escape(NOMBRE_TALLER)}</p>
  <h1 style="margin:0 0 16px;font-size:22px">Cambiar la contraseña</h1>
  <p>Hola, {escape(datos['nombre'])}. Este es el código para la cuenta <strong>{escape(datos['username'])}</strong>:</p>
  <p style="margin:20px 0;padding:16px;border-radius:12px;background:#1b1928;border:1px solid #22d3ee;text-align:center;font:700 34px/1 Consolas,monospace;letter-spacing:10px;color:#22d3ee">{datos['codigo']}</p>
  <p>Escríbalo en la pantalla de acceso junto con su contraseña nueva. Vence en {MINUTOS_CODIGO} minutos.</p>
  <p style="color:#a7a3b8;font-size:13px">Si usted no lo pidió, ignore este mensaje: su contraseña no cambia.</p>
</div>"""
    enviar_correo(datos["correo"], asunto, texto, html)


@router.post("/recuperar", response_model=MensajeRespuesta)
def recuperar_password(datos: RecuperarEntrada, tareas: BackgroundTasks):
    """Manda un código al correo de la cuenta. Responde lo mismo exista o no, para no revelar cuentas."""
    pedido = pedir_codigo(datos.username)
    if pedido:
        tareas.add_task(correo_con_codigo, pedido)
    return {"mensaje": "Si la cuenta tiene un correo registrado, le llegará un código en unos minutos"}


@router.post("/restablecer", response_model=MensajeRespuesta)
def restablecer(datos: RestablecerEntrada):
    restablecer_password(datos.username, datos.codigo, datos.password_nueva)
    return {"mensaje": "Contraseña cambiada. Ya puede iniciar sesión"}
