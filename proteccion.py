"""Protecciones para publicar el sistema en internet.

- Encabezados de seguridad en cada respuesta (CSP, anti-iframes, sin adivinar tipos, etc.).
- Modo producción (TALLER_PRODUCCION=1): sin documentación pública de la API, solo los dominios
  permitidos (TALLER_HOSTS) y no arranca si alguna cuenta sigue con la contraseña que trae el sistema.
"""

import os

from fastapi import Request

PRODUCCION = os.getenv("TALLER_PRODUCCION", "").strip() == "1"
# Dominios desde los que se puede entrar, separados por coma: «taller.ejemplo.com,www.taller.ejemplo.com»
HOSTS = [h.strip() for h in os.getenv("TALLER_HOSTS", "").split(",") if h.strip()]

# Qué puede cargar la página: solo lo del propio sitio (y las fuentes de Google).
# Ningún script de afuera ni escrito dentro del HTML puede correr.
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob:",
    "connect-src 'self'",
    "frame-src 'self' blob:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'self'",
])
# La documentación de FastAPI (/docs) carga sus archivos de un CDN: ahí no se aplica la CSP
SIN_CSP = ("/docs", "/redoc")
ESTATICOS = (".html", ".js", ".css", ".svg", ".png", ".ico", ".woff2")


def poner_encabezados(request: Request, respuesta) -> None:
    ruta = request.url.path
    encabezados = respuesta.headers
    encabezados["X-Content-Type-Options"] = "nosniff"
    encabezados["X-Frame-Options"] = "SAMEORIGIN"
    encabezados["Referrer-Policy"] = "no-referrer"
    encabezados["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
    encabezados["Cross-Origin-Resource-Policy"] = "same-origin"
    if not ruta.startswith(SIN_CSP):
        encabezados["Content-Security-Policy"] = CSP
    # Con HTTPS, el navegador recuerda usar siempre HTTPS con este sitio
    https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    if https:
        encabezados["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # Los datos del taller (JSON, PDF, Excel) no se guardan en la caché del navegador ni de un proxy
    if ruta == "/" or ruta.endswith(ESTATICOS):
        encabezados["Cache-Control"] = "no-cache"
    else:
        encabezados["Cache-Control"] = "no-store"
        encabezados["Pragma"] = "no-cache"


def revisar_antes_de_publicar() -> None:
    """En producción, no arranca con una clave secreta débil ni con contraseñas que están en el repositorio."""
    if not PRODUCCION:
        return
    from seguridad import CLAVE_SECRETA, CUENTAS_INICIALES, autenticar

    problemas = []
    if len(CLAVE_SECRETA) < 32:
        problemas.append("TALLER_CLAVE_SECRETA debe tener al menos 32 caracteres")
    for cuenta in CUENTAS_INICIALES:
        if autenticar(cuenta["username"], cuenta["password"]):
            problemas.append(f"la cuenta «{cuenta['username']}» sigue con la contraseña inicial del sistema")
    if problemas:
        raise RuntimeError("No se puede publicar todavía: " + "; ".join(problemas) + ".")
