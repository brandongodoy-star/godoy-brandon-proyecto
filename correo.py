"""Envío de correos del taller (por ahora, los códigos para recuperar la contraseña).

El servidor de correo se configura con variables de entorno o con el archivo .correo_smtp
(Git lo ignora, así la contraseña del correo nunca queda en el repositorio). Una línea por dato:

    servidor=smtp.gmail.com
    puerto=587
    usuario=cuenta.del.taller@gmail.com
    clave=contraseña de aplicación
    remitente=cuenta.del.taller@gmail.com   (opcional: si falta, se usa el usuario)

Las variables equivalentes son TALLER_SMTP_SERVIDOR, TALLER_SMTP_PUERTO, TALLER_SMTP_USUARIO,
TALLER_SMTP_CLAVE y TALLER_SMTP_REMITENTE. Sin servidor configurado el correo no sale: se guarda
como archivo .eml en la carpeta correos_salientes (también ignorada), para poder abrirlo y probar.
"""

import logging
import os
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from configuracion import CARPETA, NOMBRE_TALLER

registro = logging.getLogger("taller.correo")

RUTA_SMTP = os.getenv("TALLER_ARCHIVO_SMTP", os.path.join(CARPETA, ".correo_smtp"))
CARPETA_SALIENTES = os.getenv("TALLER_CARPETA_CORREOS", os.path.join(CARPETA, "correos_salientes"))
DATOS_SMTP = ("servidor", "puerto", "usuario", "clave", "remitente")


def configuracion_smtp() -> dict:
    """Datos del servidor de correo; vacío si no hay ninguno configurado."""
    datos = {}
    try:
        with open(RUTA_SMTP, encoding="utf-8") as archivo:
            for linea in archivo:
                clave, separador, valor = linea.partition("=")
                if separador and clave.strip() in DATOS_SMTP:
                    datos[clave.strip()] = valor.strip()
    except FileNotFoundError:
        pass
    for dato in DATOS_SMTP:
        valor = os.getenv(f"TALLER_SMTP_{dato.upper()}")
        if valor:
            datos[dato] = valor.strip()
    return datos if datos.get("servidor") else {}


def armar_mensaje(para: str, asunto: str, texto: str, html: str | None, remitente: str) -> EmailMessage:
    mensaje = EmailMessage()
    mensaje["From"] = formataddr((NOMBRE_TALLER, remitente))
    mensaje["To"] = para
    mensaje["Subject"] = asunto
    mensaje["Message-ID"] = make_msgid(domain=remitente.rpartition("@")[2] or None)
    mensaje.set_content(texto)
    if html:
        mensaje.add_alternative(html, subtype="html")
    return mensaje


def enviar_correo(para: str, asunto: str, texto: str, html: str | None = None) -> bool:
    """Envía el correo. Devuelve True si salió por el servidor y False si se guardó en correos_salientes."""
    smtp = configuracion_smtp()
    if not smtp:
        mensaje = armar_mensaje(para, asunto, texto, html, "sin-servidor@taller.local")
        os.makedirs(CARPETA_SALIENTES, exist_ok=True)
        ruta = os.path.join(CARPETA_SALIENTES, f"{datetime.now():%Y%m%d-%H%M%S-%f}.eml")
        with open(ruta, "wb") as archivo:
            archivo.write(bytes(mensaje))
        registro.warning("No hay servidor de correo configurado: el mensaje quedó en %s", ruta)
        return False
    remitente = smtp.get("remitente") or smtp.get("usuario", "")
    mensaje = armar_mensaje(para, asunto, texto, html, remitente)
    puerto = int(smtp.get("puerto") or 587)
    contexto = ssl.create_default_context()
    try:
        if puerto == 465:
            conexion = smtplib.SMTP_SSL(smtp["servidor"], puerto, context=contexto, timeout=20)
        else:
            conexion = smtplib.SMTP(smtp["servidor"], puerto, timeout=20)
        with conexion:
            if puerto != 465:
                conexion.starttls(context=contexto)
            if smtp.get("usuario"):
                conexion.login(smtp["usuario"], smtp.get("clave", ""))
            conexion.send_message(mensaje)
    except (OSError, smtplib.SMTPException):
        registro.exception("No se pudo enviar el correo a %s", para)
        return False
    return True
