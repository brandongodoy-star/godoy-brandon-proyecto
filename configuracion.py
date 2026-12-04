"""Nombre del taller y ajustes locales que no se suben a GitHub.

El correo del taller va en copia de los mensajes a los proveedores (pedidos, recibidos y daños).
Se toma de la variable TALLER_CORREO o del archivo .correo_taller (una sola línea con el correo),
que Git ignora para que el correo no quede publicado en el repositorio.
"""

import os

# El nombre que sale en los PDF y correos. En la interfaz se cambia en frontend/index.html y app.js
NOMBRE_TALLER = "Taller Godoy"

CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_CORREO = os.getenv("TALLER_ARCHIVO_CORREO", os.path.join(CARPETA, ".correo_taller"))


def correo_del_taller() -> str | None:
    correo = os.getenv("TALLER_CORREO")
    if correo:
        return correo.strip()
    try:
        with open(RUTA_CORREO, encoding="utf-8") as archivo:
            return archivo.read().strip() or None
    except FileNotFoundError:
        return None
