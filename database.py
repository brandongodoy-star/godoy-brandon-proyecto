import os
import sqlite3
from contextlib import contextmanager

CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_BD = os.getenv("TALLER_BD", os.path.join(CARPETA, "taller.db"))
RUTA_SCRIPT = os.path.join(CARPETA, "crear_bd.sql")
CARPETA_MIGRACIONES = os.path.join(CARPETA, "migraciones")

# Versión de la estructura que trae crear_bd.sql y migración que lleva a cada versión
VERSION_BD = 21
MIGRACIONES = {
    2: "002_roles_y_creditos.sql",
    3: "003_equipos.sql",
    4: "004_recepcion.sql",
    5: "005_mensajes.sql",
    6: "006_pagos_y_movimientos.sql",
    7: "007_fecha_limite.sql",
    8: "008_operaciones.sql",
    9: "009_talleres_y_comprobantes.sql",
    10: "010_proveedores_y_retrasos.sql",
    11: "011_caja_y_ayudantes.sql",
    12: "012_archivo_de_cobros.sql",
    13: "013_recuperar_contrasena.sql",
    14: "014_compras_a_proveedor.sql",
    15: "015_datos_del_proveedor.sql",
    16: "016_fecha_de_entrega.sql",
    17: "017_gamas_y_clases.sql",
    18: "018_mecanicos_ayudantes.sql",
    19: "019_pagos_al_personal.sql",
    20: "020_intentos_de_acceso.sql",
    21: "021_facturacion_sar.sql",
}


@contextmanager
def obtener_conexion():
    """Abre una conexión, confirma los cambios si todo sale bien y la cierra siempre."""
    con = sqlite3.connect(RUTA_BD)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def ejecutar_script(con: sqlite3.Connection, ruta: str) -> None:
    """Ejecuta un archivo .sql en una sola transacción: si falla, no queda nada a medias."""
    with open(ruta, encoding="utf-8") as archivo:
        script = archivo.read()
    con.executescript(f"BEGIN;\n{script}\nCOMMIT;")


def inicializar_bd():
    """Crea la base con crear_bd.sql si no tiene tablas; si es de una versión anterior, la actualiza."""
    with obtener_conexion() as con:
        tiene_tablas = con.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' LIMIT 1"
        ).fetchone()
        if not tiene_tablas:
            ejecutar_script(con, RUTA_SCRIPT)
            recalcular_gamas(con)
            return
        version = con.execute("PRAGMA user_version").fetchone()[0]
        if version >= VERSION_BD:
            recalcular_gamas(con)
            return
        # Algunas migraciones rehacen tablas que otras referencian: mientras migra se apagan las
        # llaves foráneas (así lo pide SQLite) y al terminar se revisa que todo siga bien enlazado.
        con.execute("PRAGMA foreign_keys = OFF")
        for numero, archivo in sorted(MIGRACIONES.items()):
            if numero > version:
                ejecutar_script(con, os.path.join(CARPETA_MIGRACIONES, archivo))
        con.execute("PRAGMA foreign_keys = ON")
        if con.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError("La migración dejó registros con referencias rotas")
        recalcular_gamas(con)


def recalcular_gamas(con: sqlite3.Connection) -> None:
    """La gama de cada auto depende de sus años: al arrancar se vuelve a calcular la de todos."""
    from gamas import clasificar

    filas = con.execute("SELECT id, marca, modelo, anio, transmision, categoria FROM vehiculos").fetchall()
    for fila in filas:
        gama = clasificar(fila["marca"], fila["modelo"], fila["anio"], fila["transmision"])["categoria"]
        if gama != fila["categoria"]:
            con.execute("UPDATE vehiculos SET categoria = ? WHERE id = ?", (gama, fila["id"]))
