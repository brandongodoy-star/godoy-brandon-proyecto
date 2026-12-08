"""Asistente virtual del taller.

Responde preguntas escritas en español con los datos reales del sistema, sin internet ni IA:
reconoce la intención por palabras clave y arma la respuesta según el rol de quien pregunta.
Cada rol solo recibe lo que ya puede ver en su área (el mecánico, sus trabajos; el auxiliar, sus tareas).

Entiende palabras de la calle («pisto», «troca», «chamba») y errores de escritura («inventrio»).
Si duda entre varias cosas, no muestra datos: pregunta «¿Es esto lo que busca?» y ofrece las preguntas
posibles como botones; al tocar una, responde con los datos.

Una respuesta trae el texto, unas líneas de detalle, botones para ir a la sección y preguntas sugeridas.
"""

import re
import sqlite3
import unicodedata
from datetime import date, timedelta
from difflib import SequenceMatcher

from creditos import NOMBRE_CATEGORIA, nivel_de
from gamas import NOMBRE_CLASE
from repositorios import MESES, RepositorioCaja, RepositorioPago

POCA_EXISTENCIA = 5
MAX_LINEAS = 6
PLACA = re.compile(r"\b([a-z]{3})-?(\d{4})\b")
# «¿cómo …?», «¿dónde …?»: piden los pasos, no los datos
PIDE_PASOS = re.compile(r"\b(como (hago|se|puedo|le|lo|la|registro|cobro|creo|cierro|pido|marco|acepto|agrego|entrego|reporto|empiezo|califico|recibo|doy|ingreso|anulo|abro|cambio)|donde|pasos|para que sirve|que hago para|que tengo que hacer para)\b")
NOMBRE_ESTADO = {"recibido": "Recibido", "en reparacion": "En reparación", "listo": "Listo", "entregado": "Entregado"}

SUGERENCIAS = {
    "personal": ["¿Qué carros están listos?", "¿Quién nos debe?", "¿Cómo va la caja hoy?", "¿Qué repuestos se están acabando?",
                 "¿Hay trabajos atrasados?", "¿Cuánto se cobró este mes?", "¿Quién es el mejor mecánico?", "¿Cómo registro un proyecto?"],
    "mecanico": ["¿Qué trabajos tengo?", "¿Cuántos créditos tengo?", "¿Cuántos trabajos he terminado este mes?", "¿Tengo mensajes?",
                 "¿Cómo pido material?",
                 "¿Cómo marco un trabajo como listo?"],
    "auxiliar": ["¿Qué tareas tengo?", "¿Qué pedidos vienen en camino?", "¿Tengo mensajes?", "¿Cómo acepto una tarea?"],
}


# ---------- Utilidades ----------
def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni signos: «¿Cuántos están LISTOS?» → «cuantos estan listos»."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9ñ\- ]", " ", sin_tildes).split())


def dinero(monto: float) -> str:
    return f"L {monto:,.2f}"


def con_signo(n: int) -> str:
    """+15, -5 o 0 (sin signo cuando no cambió)."""
    return f"{n:+d}" if n else "0"


def plural(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def respuesta(texto: str, lineas: list[str] | None = None, acciones: list[tuple[str, str]] | None = None,
              sugerencias: list[str] | None = None) -> dict:
    lineas = lineas or []
    if len(lineas) > MAX_LINEAS:
        lineas = lineas[:MAX_LINEAS] + [f"… y {len(lineas) - MAX_LINEAS} más"]
    return {
        "texto": texto,
        "lineas": lineas,
        "acciones": [{"texto": t, "vista": v} for t, v in acciones or []],
        "sugerencias": sugerencias or [],
    }


def grupo_de(usuario: dict) -> str:
    return {"mecanico": "mecanico", "auxiliar": "auxiliar"}.get(usuario["rol"], "personal")


# Palabras de la calle: si aparecen, se agrega la palabra clave que el asistente sí conoce
SINONIMOS = [
    (r"\b(pisto|plata|dinero|lana|billete|reales|lempiras)\b", "dinero"),
    (r"\b(trocas?|carritos?|camionetas?|naves?|vehiculos?|autos?|motos?)\b", "carros"),
    (r"\b(chambas?|chambita)\b", "trabajo"),
    (r"\b(fiados?|adeud\w*|no (han|ha) pagado|sin pagar)\b", "deuda"),
    (r"\b(refaccion\w*|piezas?|partes)\b", "repuestos"),
    (r"\b(se pueden (ir|llevar)|para entregar|ya quedaron|ya terminaron|terminados?)\b", "listos"),
    (r"\b(retrasad\w*|demorad\w*|tardad\w*|atras)\b", "atrasados"),
    (r"\b(muchachos|cipotes|chavos|tecnicos)\b", "mecanicos"),
    (r"\b(bodega|existencias)\b", "almacen"),
    (r"\b(de nuevo|que onda|como andamos|que tal el dia|que paso hoy)\b", "resumen"),
]
# Palabras que aparecen en muchas preguntas: cuentan la mitad para no decidir solas
GENERICAS = {"como va", "como vamos", "como esta", "cuantos", "estado", "pendiente", "tengo", "hacer", "general",
             "activ", "en curso"}
# Frases que dicen exactamente lo que se busca: valen el doble
FUERTES = {"debe mas", "mas debe", "mayor deud", "mas usad", "mas vendid", "mas sale", "mas se usa", "se usan",
           "mejores clientes", "mejor cliente", "clientes que mas", "mejor mecanic", "cuanto tard", "cuanto dura", "vende mas", "se vende", "tarda"}
PARECIDO = 0.85  # qué tan parecida debe ser una palabra mal escrita a la clave


def ampliar(texto: str) -> str:
    """La pregunta más las palabras clave de sus sinónimos: «cuánto pisto debe» → «… dinero deuda»."""
    return " ".join([texto, *(clave for patron, clave in SINONIMOS if re.search(patron, texto))])


def parecida(palabra: str, clave: str) -> bool:
    """«inventrio» se parece a «inventario» y «atrazados» a «atrasad»: tolera errores de escritura."""
    return max(SequenceMatcher(None, palabra[:len(clave)], clave).ratio(), SequenceMatcher(None, palabra, clave).ratio()) >= PARECIDO


def puntaje(texto: str, palabras: tuple[str, ...]) -> float:
    """Cuánto coincide la pregunta con esas palabras (o raíces, como «deb» para debe/deben/deuda).

    Una palabra exacta vale 1; mal escrita pero parecida, la mitad. Las genéricas valen la mitad y las frases fuertes, el doble.
    """
    total, sueltas = 0.0, [t for t in texto.split() if len(t) >= 4]
    for p in palabras:
        peso = 2.0 if p in FUERTES else 0.5 if p in GENERICAS else 1.0
        if re.search(rf"\b{p}", texto):
            total += peso
        elif " " not in p and len(p) >= 4 and any(parecida(t, p) for t in sueltas):
            total += peso / 2
    return total


def elegir(opciones: list, texto: str) -> tuple[bool, list]:
    """De las opciones (palabras, valor) devuelve si hay una ganadora clara y las candidatas.

    Clara: al menos una palabra exacta y medio punto por encima de la siguiente. Si no, hasta tres
    candidatas cercanas para preguntarle a la persona cuál busca.
    """
    puntos = [puntaje(texto, palabras) for palabras, _ in opciones]
    orden = sorted(range(len(opciones)), key=lambda i: -puntos[i])
    if not orden or puntos[orden[0]] <= 0:
        return False, []
    mejor = puntos[orden[0]]
    segundo = puntos[orden[1]] if len(orden) > 1 else 0
    if mejor >= 1 and mejor - segundo >= 0.5:
        return True, [opciones[orden[0]][1]]
    return False, [opciones[i][1] for i in orden if puntos[i] > 0 and puntos[i] >= mejor - 0.5][:3]


def confirmar(preguntas: list[str]) -> dict:
    """No muestra datos: pregunta si es eso lo que busca; cada botón es la solicitud ya entendida."""
    return respuesta("No estoy seguro de haber entendido. ¿Es esto lo que busca?", sugerencias=preguntas)


def clase_y_gama(f) -> str:
    """«automático, gama media»: la clase de auto y su gama, para nombrar cada vehículo."""
    return f"{NOMBRE_CLASE[f['transmision']]}, {NOMBRE_CATEGORIA[f['categoria']].lower()}"


def auto(f) -> str:
    return f"{f['placa']} · {f['marca']} {f['modelo']} ({clase_y_gama(f)})"


# ---------- Respuestas para administración y recepción ----------
def vehiculo_orden(con, where: str, args=()) -> list[sqlite3.Row]:
    return con.execute(
        f"""SELECT o.id, o.estado, o.fecha_limite, o.fecha_ingreso, v.placa, v.marca, v.modelo, v.anio,
                   v.transmision, v.categoria,
                   c.nombre AS cliente, c.telefono, m.nombre AS lider
            FROM ordenes_servicio o JOIN vehiculos v ON v.id = o.vehiculo_id
            JOIN clientes c ON c.id = v.cliente_id JOIN mecanicos m ON m.id = o.mecanico_id
            WHERE {where} ORDER BY o.id DESC""", args).fetchall()


def p_listos(con, _u):
    filas = vehiculo_orden(con, "o.estado = 'listo'")
    if not filas:
        return respuesta("No hay vehículos listos por ahora.", acciones=[("Ver proyectos", "ordenes")])
    return respuesta(f"Hay {plural(len(filas), 'vehículo listo', 'vehículos listos')} esperando al cliente:",
                     [f"{auto(f)} — {f['cliente']} ({f['telefono']})" for f in filas],
                     [("Ver proyectos", "ordenes"), ("Ir a cobros", "cobros")])


def p_taller(con, _u):
    cuentas = dict(con.execute("SELECT estado, COUNT(*) FROM ordenes_servicio GROUP BY estado").fetchall())
    activos = sum(cuentas.get(e, 0) for e in ("recibido", "en reparacion", "listo"))
    return respuesta(f"Hay {plural(activos, 'vehículo', 'vehículos')} en el taller sin entregar:",
                     [f"{NOMBRE_ESTADO[e]}: {cuentas.get(e, 0)}" for e in NOMBRE_ESTADO],
                     [("Ver tablero de proyectos", "ordenes")])


def p_atrasados(con, _u):
    filas = vehiculo_orden(con, "o.estado IN ('recibido', 'en reparacion') AND o.fecha_limite < ?", (date.today().isoformat(),))
    if not filas:
        return respuesta("Ningún trabajo está pasado de su fecha límite. ¡Todo a tiempo!", acciones=[("Ver proyectos", "ordenes")])
    return respuesta(f"{plural(len(filas), 'trabajo pasó', 'trabajos pasaron')} de la fecha que pidió el cliente:",
                     [f"{auto(f)} — vencía el {f['fecha_limite']} · líder {f['lider']}" for f in filas],
                     [("Ver proyectos", "ordenes")])


def p_deudas(con, _u):
    deben = [c for c in RepositorioPago(con).cobros() if c["saldo"] > 0 and c["estado"] in ("listo", "entregado")]
    if not deben:
        return respuesta("Nadie debe: todos los trabajos terminados están pagados.", acciones=[("Ir a cobros", "cobros")])
    deben.sort(key=lambda c: (-c["meses_retraso"], -c["saldo"]))
    retrasados = sum(1 for c in deben if c["meses_retraso"] >= 1)
    texto = f"Hay {dinero(sum(c['saldo'] for c in deben))} por cobrar en {plural(len(deben), 'trabajo terminado', 'trabajos terminados')}"
    texto += f"; {plural(retrasados, 'lleva', 'llevan')} más de un mes de retraso:" if retrasados else ":"
    return respuesta(texto, [
        f"{c['cliente']} · {c['placa']} — debe {dinero(c['saldo'])}"
        + (f" ({plural(c['meses_retraso'], 'mes', 'meses')} de retraso)" if c["meses_retraso"] else "")
        for c in deben], [("Ir a cobros", "cobros")])


def p_caja(con, _u):
    r = RepositorioCaja(con).resumen(date.today().isoformat())
    estado = "ya está cerrada" if r["cerrada"] else "está abierta"
    return respuesta(f"La caja de hoy {estado}. Se ha cobrado {dinero(r['total'])} en {plural(r['cobros'], 'cobro', 'cobros')}:",
                     [f"Efectivo: {dinero(r['efectivo'])}", f"Tarjeta: {dinero(r['tarjeta'])}", f"Transferencia: {dinero(r['transferencia'])}"],
                     [("Ir al cierre de caja", "caja")])


def p_inventario(con, u):
    filas = con.execute("SELECT nombre, existencia FROM repuestos WHERE existencia <= ? ORDER BY existencia, nombre",
                        (POCA_EXISTENCIA,)).fetchall()
    if not filas:
        return respuesta("Todos los repuestos tienen buena existencia.", acciones=[("Ver almacén", "repuestos")])
    return respuesta(f"{plural(len(filas), 'repuesto se está acabando', 'repuestos se están acabando')}:",
                     [f"{f['nombre']}: {'agotado' if f['existencia'] == 0 else f'quedan {f[1]}'}" for f in filas],
                     [("Ver almacén", "repuestos")] + ([("Hacer un pedido", "proveedores")] if u["rol"] == "administrador" else []))


def p_mecanicos(con, _u):
    filas = con.execute(
        """SELECT m.nombre, m.creditos,
                  (SELECT COUNT(*) FROM ordenes_servicio o WHERE o.mecanico_id = m.id AND o.estado IN ('recibido', 'en reparacion')) AS carga
           FROM mecanicos m WHERE m.activo = 1 ORDER BY m.creditos DESC""").fetchall()
    libres = [f["nombre"] for f in filas if f["carga"] == 0]
    lineas = [f"{f['nombre']} — {nivel_de(f['creditos'])['nombre']}, {f['creditos']} créditos, {f['carga']} en curso" for f in filas]
    texto = f"Hay {plural(len(filas), 'mecánico activo', 'mecánicos activos')}."
    texto += f" Sin trabajo ahora: {', '.join(libres)}." if libres else " Todos tienen trabajo ahora."
    return respuesta(texto, lineas, [("Ver mecánicos", "mecanicos"), ("Ver puntuaciones", "puntuaciones")])


def p_pedidos(con, u):
    if u["rol"] != "administrador":
        return respuesta("Los pedidos a proveedores los maneja la administración.")
    filas = con.execute(
        """SELECT p.id, p.estado, p.fecha_estimada, pr.nombre FROM pedidos p JOIN proveedores pr ON pr.id = p.proveedor_id
           WHERE p.estado <> 'recibido' ORDER BY p.id""").fetchall()
    if not filas:
        return respuesta("No hay pedidos pendientes con los proveedores.", acciones=[("Ver proveedores", "proveedores")])
    return respuesta(f"Hay {plural(len(filas), 'pedido pendiente', 'pedidos pendientes')}:", [
        f"PED-{f['id']:06d} · {f['nombre']} — " + ("en camino" + (f", llega {f['fecha_estimada']}" if f["fecha_estimada"] else "")
                                                   if f["estado"] == "en_camino" else "sin despachar")
        for f in filas], [("Ver proveedores", "proveedores")])


def p_traslados(con, _u):
    filas = con.execute(
        """SELECT t.titulo, t.estado, u.nombre AS auxiliar FROM tareas t LEFT JOIN usuarios u ON u.id = t.asignado_a
           WHERE t.estado <> 'realizada' ORDER BY t.estado DESC, t.id""").fetchall()
    if not filas:
        return respuesta("No hay traslados pendientes.", acciones=[("Ver traslados", "traslados")])
    return respuesta(f"Hay {plural(len(filas), 'traslado pendiente', 'traslados pendientes')}:", [
        f"{f['titulo']} — " + (f"en curso con {f['auxiliar']}" if f["estado"] == "aceptada" else "por aceptar")
        for f in filas], [("Ver traslados", "traslados")])


def p_bandeja(con, _u):
    peticiones = con.execute("SELECT COUNT(*) FROM peticiones WHERE estado = 'pendiente'").fetchone()[0]
    reportes = con.execute("SELECT COUNT(*) FROM reportes WHERE estado = 'abierto'").fetchone()[0]
    mensajes = con.execute("SELECT COUNT(*) FROM mensajes WHERE direccion = 'a_recepcion' AND leido = 0").fetchone()[0]
    avisos = con.execute("SELECT COUNT(*) FROM avisos_auxiliar WHERE estado = 'abierto'").fetchone()[0]
    pendientes = peticiones + reportes + mensajes + avisos
    return respuesta("La bandeja está al día." if not pendientes else f"Tiene {plural(pendientes, 'cosa', 'cosas')} por atender en la bandeja:",
                     [f"Peticiones de material: {peticiones}", f"Reportes sin resolver: {reportes}",
                      f"Mensajes de mecánicos sin leer: {mensajes}", f"Avisos de auxiliares: {avisos}"] if pendientes else [],
                     [("Abrir la bandeja", "bandeja")])


def p_resumen(con, u):
    taller = p_taller(con, u)
    deudas = p_deudas(con, u)
    caja = p_caja(con, u)
    return respuesta("Así va el taller:", [taller["texto"].rstrip(":") + ".", deudas["texto"].split(";")[0].rstrip(":") + ".",
                                          caja["texto"].rstrip(":") + "."],
                     [("Ver resumen", "resumen")])


# ---------- Preguntas avanzadas para administración y recepción ----------
def mes_de(dia: date) -> str:
    return dia.strftime("%Y-%m")


def cobrado_en(con, mes: str) -> dict:
    """Lo cobrado ese mes (pagos de proyectos y ventas sueltas) por forma de pago."""
    return dict(con.execute(
        """SELECT metodo, SUM(monto) FROM (SELECT metodo, monto, fecha FROM pagos UNION ALL SELECT metodo, total, fecha FROM ventas)
           WHERE substr(fecha, 1, 7) = ? GROUP BY metodo""", (mes,)).fetchall())


def p_ingresos(con, _u):
    hoy = date.today()
    este, antes = cobrado_en(con, mes_de(hoy)), cobrado_en(con, mes_de(hoy.replace(day=1) - timedelta(days=1)))
    total, total_antes = sum(este.values()), sum(antes.values())
    texto = f"En {MESES[hoy.month - 1].lower()} se ha cobrado {dinero(total)}"
    if total_antes:
        cambio = (total - total_antes) / total_antes * 100
        texto += f"; el mes pasado fueron {dinero(total_antes)} ({'+' if cambio >= 0 else ''}{cambio:.0f} %)."
    else:
        texto += "."
    return respuesta(texto, [f"{m.capitalize()}: {dinero(este.get(m, 0))}" for m in ("efectivo", "tarjeta", "transferencia")],
                     [("Ver historial de cobros", "historial")])


def p_mejor_mecanico(con, _u):
    filas = con.execute(
        """SELECT m.nombre, m.creditos,
                  (SELECT COALESCE(SUM(c.puntos), 0) FROM movimientos_credito c
                   WHERE c.mecanico_id = m.id AND substr(c.fecha, 1, 7) = :mes) AS puntos_mes,
                  (SELECT COUNT(*) FROM ordenes_servicio o WHERE o.mecanico_id = m.id AND o.estado IN ('listo', 'entregado')
                   AND substr(COALESCE(o.fecha_listo, o.fecha_ingreso), 1, 7) = :mes) AS terminados_mes,
                  (SELECT COUNT(*) FROM ordenes_servicio o WHERE o.mecanico_id = m.id AND o.calificacion = 'excelente') AS excelentes
           FROM mecanicos m WHERE m.activo = 1 ORDER BY puntos_mes DESC, m.creditos DESC""", {"mes": mes_de(date.today())}).fetchall()
    if not filas:
        return respuesta("No hay mecánicos activos.", acciones=[("Ver mecánicos", "mecanicos")])
    primero = filas[0]
    if primero["puntos_mes"] > 0:
        texto = f"Este mes el que más créditos ha ganado es {primero['nombre']}: {primero['puntos_mes']:+d}."
    else:
        primero = max(filas, key=lambda f: f["creditos"])
        texto = f"Este mes nadie ha ganado créditos todavía. Por créditos totales va primero {primero['nombre']} ({primero['creditos']})."
    return respuesta(texto, [
        f"{f['nombre']} — {con_signo(f['puntos_mes'])} este mes, {plural(f['terminados_mes'], 'trabajo terminado', 'trabajos terminados')}, "
        f"{plural(f['excelentes'], 'excelente', 'excelentes')} · {nivel_de(f['creditos'])['nombre']}" for f in filas],
        [("Ver puntuaciones", "puntuaciones")])


def p_mayor_deuda(con, _u):
    por_cliente: dict[str, list] = {}
    for c in RepositorioPago(con).cobros():
        if c["saldo"] > 0 and c["estado"] in ("listo", "entregado"):
            por_cliente.setdefault(c["cliente"], []).append(c)
    if not por_cliente:
        return respuesta("Nadie debe: todos los trabajos terminados están pagados.", acciones=[("Ir a cobros", "cobros")])
    orden = sorted(por_cliente.items(), key=lambda par: -sum(c["saldo"] for c in par[1]))
    cliente, cobros = orden[0]
    texto = f"El cliente que más debe es {cliente}: {dinero(sum(c['saldo'] for c in cobros))}"
    texto += f" en {plural(len(cobros), 'trabajo', 'trabajos')}." if len(cobros) > 1 else f" del {cobros[0]['placa']}."
    return respuesta(texto, [f"{nombre} — {dinero(sum(c['saldo'] for c in lista))}"
                             + (f", el más atrasado lleva {plural(max(c['meses_retraso'] for c in lista), 'mes', 'meses')}"
                                if max(c["meses_retraso"] for c in lista) else "") for nombre, lista in orden],
                     [("Ir a cobros", "cobros")])


def p_repuestos_usados(con, _u):
    filas = con.execute(
        """SELECT r.nombre, r.existencia, SUM(x.cantidad) AS usados
           FROM (SELECT repuesto_id, cantidad FROM detalle_orden UNION ALL SELECT repuesto_id, cantidad FROM ventas) x
           JOIN repuestos r ON r.id = x.repuesto_id GROUP BY r.id ORDER BY usados DESC, r.nombre LIMIT 5""").fetchall()
    if not filas:
        return respuesta("Todavía no se ha usado ni vendido ningún repuesto.", acciones=[("Ver almacén", "repuestos")])
    return respuesta(f"El repuesto que más sale es {filas[0]['nombre']}, con {filas[0]['usados']} unidades entre trabajos y ventas:",
                     [f"{f['nombre']}: {f['usados']} usados o vendidos · quedan {f['existencia']}" for f in filas],
                     [("Ver almacén", "repuestos")])


def p_mejores_clientes(con, _u):
    filas = con.execute(
        """SELECT c.nombre, COUNT(o.id) AS visitas,
                  COALESCE((SELECT SUM(p.monto) FROM pagos p JOIN ordenes_servicio o2 ON o2.id = p.orden_id
                            JOIN vehiculos v2 ON v2.id = o2.vehiculo_id WHERE v2.cliente_id = c.id), 0) AS pagado
           FROM clientes c JOIN vehiculos v ON v.cliente_id = c.id JOIN ordenes_servicio o ON o.vehiculo_id = v.id
           GROUP BY c.id ORDER BY pagado DESC, visitas DESC LIMIT 5""").fetchall()
    if not filas:
        return respuesta("Todavía no hay clientes con trabajos.", acciones=[("Ver clientes", "clientes")])
    return respuesta(f"El cliente que más ha pagado es {filas[0]['nombre']}, con {dinero(filas[0]['pagado'])}:",
                     [f"{f['nombre']} — {dinero(f['pagado'])} en {plural(f['visitas'], 'trabajo', 'trabajos')}" for f in filas],
                     [("Ver clientes", "clientes")])


def p_tiempos(con, _u):
    general = con.execute(
        """SELECT AVG(julianday(fecha_listo) - julianday(fecha_ingreso)), COUNT(*),
                  SUM(fecha_limite IS NOT NULL), SUM(fecha_limite IS NOT NULL AND date(fecha_listo) <= fecha_limite)
           FROM ordenes_servicio WHERE fecha_listo IS NOT NULL""").fetchone()
    if not general[1]:
        return respuesta("Todavía no hay trabajos terminados para medir el tiempo.", acciones=[("Ver proyectos", "ordenes")])
    filas = con.execute(
        """SELECT m.nombre, AVG(julianday(o.fecha_listo) - julianday(o.fecha_ingreso)) AS dias, COUNT(*) AS n
           FROM ordenes_servicio o JOIN mecanicos m ON m.id = o.mecanico_id WHERE o.fecha_listo IS NOT NULL
           GROUP BY m.id ORDER BY dias""").fetchall()
    texto = f"Un trabajo tarda en promedio {general[0]:.1f} días desde que entra hasta que queda listo."
    if general[2]:
        texto += f" El {general[3] / general[2] * 100:.0f} % de los que tenían fecha límite salió a tiempo."
    return respuesta(texto, [f"{f['nombre']} — {f['dias']:.1f} días en promedio ({plural(f['n'], 'trabajo', 'trabajos')})" for f in filas],
                     [("Ver proyectos", "ordenes")])


CALIFICACIONES = {"excelente": "Excelente", "bien": "Bueno", "con problemas": "Con fallas", "rehacer": "Requiere retrabajo"}


def p_calificaciones(con, _u):
    cuentas = dict(con.execute(
        "SELECT calificacion, COUNT(*) FROM ordenes_servicio WHERE calificacion IS NOT NULL GROUP BY calificacion").fetchall())
    total = sum(cuentas.values())
    if not total:
        return respuesta("Todavía no hay trabajos calificados.", acciones=[("Ver puntuaciones", "puntuaciones")])
    return respuesta(f"De {plural(total, 'trabajo calificado', 'trabajos calificados')}, "
                     f"el {cuentas.get('excelente', 0) / total * 100:.0f} % salió excelente:",
                     [f"{nombre}: {cuentas.get(clave, 0)}" for clave, nombre in CALIFICACIONES.items()],
                     [("Ver puntuaciones", "puntuaciones")])


def p_marcas(con, _u):
    filas = con.execute(
        """SELECT v.marca, COUNT(*) AS n FROM ordenes_servicio o JOIN vehiculos v ON v.id = o.vehiculo_id
           GROUP BY v.marca ORDER BY n DESC, v.marca LIMIT 5""").fetchall()
    if not filas:
        return respuesta("Todavía no hay trabajos registrados.", acciones=[("Ver vehículos", "vehiculos")])
    def reparto(columna, nombres):
        filas_ = con.execute(
            f"""SELECT v.{columna}, COUNT(*) FROM ordenes_servicio o JOIN vehiculos v ON v.id = o.vehiculo_id
                GROUP BY v.{columna} ORDER BY 2 DESC""").fetchall()
        return ", ".join(f"{nombres[c[0]]} {c[1]}" for c in filas_)
    return respuesta(f"La marca que más atendemos es {filas[0]['marca']}, con {plural(filas[0]['n'], 'trabajo', 'trabajos')}:",
                     [f"{f['marca']}: {f['n']}" for f in filas]
                     + ["Por gama: " + reparto("categoria", NOMBRE_CATEGORIA),
                        "Por clase: " + reparto("transmision", {k: v.capitalize() for k, v in NOMBRE_CLASE.items()})],
                     [("Ver vehículos", "vehiculos")])


def p_placa(con, u, placa: str):
    vehiculo = con.execute(
        """SELECT v.id, v.placa, v.marca, v.modelo, v.anio, v.transmision, v.categoria, c.nombre AS cliente, c.telefono
           FROM vehiculos v JOIN clientes c ON c.id = v.cliente_id WHERE REPLACE(UPPER(v.placa), '-', '') = ?""",
        (placa,)).fetchone()
    if vehiculo is None:
        return respuesta(f"No encontré ningún vehículo con la placa {placa[:3]}-{placa[3:]}.", acciones=[("Ver vehículos", "vehiculos")])
    orden = con.execute(
        """SELECT o.id, o.estado, o.fecha_limite, m.nombre AS lider FROM ordenes_servicio o JOIN mecanicos m ON m.id = o.mecanico_id
           WHERE o.vehiculo_id = ? ORDER BY o.id DESC LIMIT 1""", (vehiculo["id"],)).fetchone()
    texto = (f"{vehiculo['placa']} es un {vehiculo['marca']} {vehiculo['modelo']} {vehiculo['anio']} "
             f"({clase_y_gama(vehiculo)}) de {vehiculo['cliente']} ({vehiculo['telefono']}).")
    lineas = []
    if orden:
        cobro = RepositorioPago(con).cobro(orden["id"])
        lineas = [f"Último proyecto: #{orden['id']} — {NOMBRE_ESTADO[orden['estado']]}", f"Líder: {orden['lider']}",
                  f"Total {dinero(cobro['total'])} · pagado {dinero(cobro['pagado'])} · saldo {dinero(cobro['saldo'])}"]
        if orden["fecha_limite"] and orden["estado"] in ("recibido", "en reparacion"):
            lineas.append(f"Fecha límite: {orden['fecha_limite']}")
    else:
        lineas = ["No tiene proyectos registrados."]
    return respuesta(texto, lineas, [("Ver proyectos", "ordenes"), ("Ver cobros", "cobros")])


# ---------- Respuestas para el mecánico ----------
def mis_trabajos(con, u, extra: str = "", args=()):
    return con.execute(
        f"""SELECT o.id, o.estado, o.fecha_limite, v.placa, v.marca, v.modelo, v.transmision, v.categoria,
                   o.mecanico_id = :m AS soy_lider
            FROM ordenes_servicio o JOIN vehiculos v ON v.id = o.vehiculo_id
            WHERE (o.mecanico_id = :m OR EXISTS (SELECT 1 FROM equipo_orden e WHERE e.orden_id = o.id AND e.mecanico_id = :m))
            {extra} ORDER BY o.id DESC""", {"m": u["mecanico_id"], **dict(args)}).fetchall()


def m_trabajos(con, u):
    filas = mis_trabajos(con, u, "AND o.estado IN ('recibido', 'en reparacion', 'listo')")
    if not filas:
        return respuesta("No tiene trabajos activos ahora.", acciones=[("Ver mis trabajos", "trabajos")])
    return respuesta(f"Tiene {plural(len(filas), 'trabajo activo', 'trabajos activos')}:", [
        f"{auto(f)} — {NOMBRE_ESTADO[f['estado']]}" + (" (usted es el líder)" if f["soy_lider"] else "")
        for f in filas], [("Ver mis trabajos", "trabajos")])


def m_atrasados(con, u):
    filas = mis_trabajos(con, u, "AND o.estado IN ('recibido', 'en reparacion') AND o.fecha_limite < :hoy", {"hoy": date.today().isoformat()})
    if not filas:
        return respuesta("Ninguno de sus trabajos está atrasado.", acciones=[("Ver mis trabajos", "trabajos")])
    return respuesta(f"{plural(len(filas), 'trabajo suyo pasó', 'trabajos suyos pasaron')} de la fecha límite:",
                     [f"{auto(f)} — vencía el {f['fecha_limite']}" for f in filas],
                     [("Ver mis trabajos", "trabajos")])


def m_creditos(con, u):
    creditos = con.execute("SELECT creditos FROM mecanicos WHERE id = ?", (u["mecanico_id"],)).fetchone()[0]
    nivel = nivel_de(creditos)
    texto = f"Tiene {creditos} créditos: es {nivel['nombre']}."
    if nivel["siguiente"]:
        texto += f" Le faltan {nivel['siguiente']['minimo'] - creditos} para llegar a {nivel['siguiente']['nombre']}."
    else:
        texto += " Ya está en el nivel más alto."
    return respuesta(texto, ["Los créditos suben o bajan según cómo califica recepción cada trabajo terminado.",
                             "Los autos Premium y de Lujo valen más créditos."], [("Ver mi perfil", "perfil")])


def m_historial(con, u):
    mes = mes_de(date.today())
    fila = con.execute(
        """SELECT COUNT(*) AS total, COALESCE(SUM(substr(COALESCE(o.fecha_listo, o.fecha_ingreso), 1, 7) = :mes), 0) AS mes,
                  COALESCE(SUM(o.calificacion = 'excelente'), 0) AS excelentes
           FROM ordenes_servicio o
           WHERE (o.mecanico_id = :m OR EXISTS (SELECT 1 FROM equipo_orden e WHERE e.orden_id = o.id AND e.mecanico_id = :m))
             AND o.estado IN ('listo', 'entregado')""", {"m": u["mecanico_id"], "mes": mes}).fetchone()
    puntos = con.execute("SELECT COALESCE(SUM(puntos), 0) FROM movimientos_credito WHERE mecanico_id = ? AND substr(fecha, 1, 7) = ?",
                         (u["mecanico_id"], mes)).fetchone()[0]
    return respuesta(f"Este mes ha terminado {plural(fila['mes'], 'trabajo', 'trabajos')} y su saldo de créditos del mes es {con_signo(puntos)}.",
                     [f"En total ha terminado {plural(fila['total'], 'trabajo', 'trabajos')}.",
                      f"Calificados como excelentes: {fila['excelentes']}."], [("Ver mi perfil", "perfil")])


def m_mensajes(con, u):
    mensajes = con.execute("SELECT COUNT(*) FROM mensajes WHERE mecanico_id = ? AND direccion = 'a_mecanico' AND leido = 0",
                           (u["mecanico_id"],)).fetchone()[0]
    pendientes = con.execute("SELECT COUNT(*) FROM peticiones WHERE mecanico_id = ? AND estado = 'pendiente'", (u["mecanico_id"],)).fetchone()[0]
    por_recibir = con.execute("SELECT COUNT(*) FROM peticiones WHERE mecanico_id = ? AND estado = 'enviada' AND recibida_en IS NULL",
                              (u["mecanico_id"],)).fetchone()[0]
    return respuesta(f"Tiene {plural(mensajes, 'mensaje nuevo', 'mensajes nuevos')} de recepción.",
                     [f"Peticiones de material esperando respuesta: {pendientes}", f"Material enviado que falta confirmar: {por_recibir}"],
                     [("Abrir la bandeja", "bandeja")])


# ---------- Respuestas para el auxiliar ----------
def a_tareas(con, u):
    filas = con.execute(
        "SELECT titulo, estado, asignado_a FROM tareas WHERE estado <> 'realizada' AND (asignado_a = ? OR asignado_a IS NULL) ORDER BY estado DESC, id",
        (u["id"],)).fetchall()
    if not filas:
        return respuesta("No tiene tareas pendientes.", acciones=[("Ver mis trabajos", "trabajos")])
    en_curso = sum(1 for f in filas if f["estado"] == "aceptada")
    partes = [plural(en_curso, "tarea en curso", "tareas en curso")] if en_curso else []
    if len(filas) - en_curso:
        partes.append(f"{len(filas) - en_curso} por aceptar" if en_curso else plural(len(filas) - en_curso, "tarea por aceptar", "tareas por aceptar"))
    return respuesta(f"Tiene {' y '.join(partes)}:",
                     [f"{f['titulo']} — {'en curso' if f['estado'] == 'aceptada' else 'por aceptar'}" for f in filas],
                     [("Abrir la bandeja", "bandeja"), ("Ver mis trabajos", "trabajos")])


def a_pedidos(con, _u):
    filas = con.execute(
        """SELECT p.id, p.fecha_estimada, pr.nombre FROM pedidos p JOIN proveedores pr ON pr.id = p.proveedor_id
           WHERE p.estado = 'en_camino' ORDER BY p.fecha_estimada""").fetchall()
    if not filas:
        return respuesta("No viene ningún pedido en camino.", acciones=[("Ver pedidos", "pedidos")])
    return respuesta(f"{plural(len(filas), 'pedido viene', 'pedidos vienen')} en camino:", [
        f"PED-{f['id']:06d} · {f['nombre']}"
        + (f", llega {f['fecha_estimada']}" if f["fecha_estimada"] else "") for f in filas], [("Ver pedidos", "pedidos")])


def a_mensajes(con, u):
    n = con.execute("SELECT COUNT(*) FROM mensajes_auxiliar WHERE usuario_id = ? AND direccion = 'a_auxiliar' AND leido = 0",
                    (u["id"],)).fetchone()[0]
    return respuesta(f"Tiene {plural(n, 'mensaje nuevo', 'mensajes nuevos')} de recepción.", acciones=[("Abrir la bandeja", "bandeja")])


def a_placa(con, u, placa: str):
    filas = con.execute(
        """SELECT t.titulo, t.estado FROM tareas t JOIN vehiculos v ON v.id = t.vehiculo_id
           WHERE REPLACE(UPPER(v.placa), '-', '') = ? AND (t.asignado_a = ? OR t.asignado_a IS NULL) ORDER BY t.id DESC""",
        (placa, u["id"])).fetchall()
    if not filas:
        return respuesta(f"No tiene tareas con el vehículo {placa[:3]}-{placa[3:]}.")
    return respuesta(f"Sus tareas con {placa[:3]}-{placa[3:]}:", [f"{f['titulo']} — {f['estado']}" for f in filas],
                     [("Ver mis trabajos", "trabajos")])


def m_placa(con, u, placa: str):
    filas = mis_trabajos(con, u, "AND REPLACE(UPPER(v.placa), '-', '') = :placa", {"placa": placa})
    if not filas:
        return respuesta(f"No tiene trabajos con la placa {placa[:3]}-{placa[3:]}.")
    f = filas[0]
    return respuesta(f"{auto(f)}: {NOMBRE_ESTADO[f['estado']]}"
                     + (" — usted es el líder." if f["soy_lider"] else "."),
                     [f"Fecha límite: {f['fecha_limite']}"] if f["fecha_limite"] else [], [("Ver mis trabajos", "trabajos")])


# ---------- Guías paso a paso ----------
# (palabras clave, título, pasos, sección)
GUIAS = {
    "personal": [
        (("proyecto", "orden", "ingres", "recib", "registr", "nuevo"), "Registrar un proyecto",
         ["Vaya a Proyectos y presione «Nuevo proyecto».", "Elija el vehículo (o regístrelo antes en Vehículos con su cliente).",
          "Escriba el diagnóstico, la fecha límite y las indicaciones del cliente.", "Asigne el mecánico líder y, si quiere, su equipo."], "ordenes"),
        (("cobr", "pag", "anticipo", "factura", "abono"), "Cobrar un trabajo",
         ["Vaya a Cobros y busque el proyecto.", "Presione «Registrar pago» y escriba el monto y la forma de pago.",
          "Antes de que el trabajo esté listo solo se aceptan anticipos.", "Al terminar puede imprimir la factura; todas quedan en «Historial de cobros»."], "cobros"),
        (("caja", "cierr", "cuadr"), "Cerrar la caja",
         ["Vaya a Cierre de caja.", "Cuente el efectivo y escríbalo: el sistema dice si cuadra, sobra o falta.",
          "Presione «Cerrar caja del día»; queda un PDF en el historial.", "Con la caja cerrada no se registran más cobros ese día."], "caja"),
        (("pedido", "proveedor", "compr"), "Pedir producto a un proveedor",
         ["Vaya a Proveedores y presione «Nuevo pedido».", "Elija el proveedor y los productos con su cantidad.",
          "Cuando el proveedor lo despache, márquelo «En camino» con su fecha de llegada.", "Al llegar, se confirma la recepción y entra al almacén."], "proveedores"),
        (("traslad", "auxiliar", "llev", "trae"), "Crear un traslado",
         ["Vaya a Traslados y presione «Nuevo traslado».", "Elija el tipo: llevar pieza, recibir producto o mover un vehículo.",
          "Asígnelo a un auxiliar o déjelo para cualquiera.", "El auxiliar lo acepta y lo marca como realizado."], "traslados"),
        (("peticion", "material", "bandeja"), "Atender una petición de material",
         ["Abra la Bandeja, pestaña «Peticiones de material».", "«Aceptar y enviar» descuenta el almacén y crea el traslado de la pieza.",
          "O rechácela escribiendo el motivo."], "bandeja"),
        (("entreg",), "Entregar un vehículo",
         ["Abra el proyecto en Proyectos cuando esté «Listo».", "Presione «Entregar vehículo».",
          "No hace falta calificar al mecánico para entregarlo."], "ordenes"),
        (("calific", "puntu"), "Calificar a un líder",
         ["Vaya a Puntuaciones, pestaña «Líderes por calificar».", "Elija Excelente, Bueno, Con fallas o Requiere retrabajo.",
          "Se puede calificar antes o después de entregar; sube o baja los créditos del equipo."], "puntuaciones"),
        (("cuenta", "usuario", "contrasena", "clave"), "Crear una cuenta",
         ["Solo la administración entra a Cuentas.", "Presione «Nueva cuenta», elija el rol y escriba usuario y contraseña.",
          "Las cuentas de mecánico se vinculan con su ficha de mecánico."], "usuarios"),
        (("excel", "pdf", "listado", "imprim"), "Sacar listados en Excel o PDF",
         ["Vaya a Administración, panel «Hojas y listados».", "Descargue los reportes o los cobros en Excel, o el listado de reportes en PDF."],
         "administracion"),
    ],
    "mecanico": [
        (("material", "pid", "repuesto", "pieza"), "Pedir material",
         ["Abra el trabajo en Mis trabajos.", "En «Pedir al almacén» elija el repuesto y la cantidad.",
          "Recepción la acepta y un auxiliar le lleva la pieza a su taller.", "Cuando la tenga en la mano, presione «Recibido» en la Bandeja."], "trabajos"),
        (("listo", "termin", "marc"), "Marcar un trabajo como listo",
         ["Solo el líder puede hacerlo.", "Primero califique a cada miembro del equipo.",
          "Presione «Marcar como listo»: recepción recibe el aviso."], "trabajos"),
        (("empez", "inici", "comenz"), "Empezar un trabajo",
         ["Abra el trabajo en Mis trabajos.", "Si es el líder, presione «Empezar reparación»."], "trabajos"),
        (("calific", "equipo", "tarea", "asign"), "Dirigir a su equipo",
         ["Como líder, abra el trabajo y vaya a «Equipo».", "Asigne una tarea a cada miembro y califique su trabajo.",
          "Si alguien falla, puede reportarlo."], "trabajos"),
        (("report",), "Hacer un reporte",
         ["Vaya a Reportes y presione «Nuevo reporte».", "Elija el tipo (equipo, repuestos, seguridad u otro) y descríbalo."], "reportes"),
        (("mensaj", "escrib", "recepcion", "avis"), "Escribir a recepción",
         ["Abra la Bandeja y presione «Escribir a recepción».", "Solo se puede mientras tenga un proyecto activo."], "bandeja"),
    ],
    "auxiliar": [
        (("acept", "tom"), "Aceptar una tarea",
         ["En la Bandeja, en «Trabajos por recibir», presione «Aceptar».", "La tarea pasa a Trabajos como «En curso»."], "bandeja"),
        (("realiz", "termin", "list", "marc"), "Terminar una tarea",
         ["Vaya a Trabajos.", "Presione «Marcar como realizada» y, si quiere, anote algo."], "trabajos"),
        (("pedido", "recib", "llega", "camion"), "Recibir un pedido",
         ["Vaya a Pedidos.", "Revise el producto y presione «Recibido» cuando llegue el pedido."], "pedidos"),
        (("report", "avis", "problema", "dano"), "Avisar un problema",
         ["Vaya a Reportes y avisos y escriba lo que pasó.", "La administración lo ve y lo marca como visto."], "reportes"),
    ],
}

# Intenciones con datos: (palabras clave, función)
INTENCIONES = {
    "personal": [
        (("listo", "listos", "terminad", "recoger", "esperan", "por entregar"), p_listos),
        (("atrasad", "vencid", "tarde", "limite", "a tiempo"), p_atrasados),
        (("deb", "deud", "saldo", "por cobrar", "cobr", "moros", "pag", "retras", "dinero"), p_deudas),
        (("caja", "cobrado hoy", "efectivo", "tarjeta", "transferencia", "vendi", "dinero"), p_caja),
        (("existencia", "inventario", "repuest", "almacen", "agot", "acab", "stock", "pieza", "falt"), p_inventario),
        (("mecanic", "credit", "nivel", "maestro", "libre", "disponible", "ocupad"), p_mecanicos),
        (("pedido", "proveedor", "camion", "camino", "compra"), p_pedidos),
        (("traslad", "auxiliar", "tarea", "llevar", "traer"), p_traslados),
        (("bandeja", "peticion", "mensaj", "reporte", "aviso", "pendiente"), p_bandeja),
        (("taller", "reparacion", "en curso", "activ", "cuantos", "carros", "autos", "vehiculos", "proyectos", "ordenes", "estado"), p_taller),
        (("resumen", "como va", "como vamos", "como esta", "novedad", "general"), p_resumen),
        # Avanzadas
        (("este mes", "mes pasado", "del mes", "mensual", "cobr", "ingres", "ganamos", "ganancia"), p_ingresos),
        (("mejor", "mejor mecanic", "ranking", "destac", "productiv"), p_mejor_mecanico),
        (("debe mas", "mas debe", "mayor deud", "mayor saldo", "debe mucho"), p_mayor_deuda),
        (("mas usad", "mas vendid", "mas sale", "mas se usa", "se usan", "vende mas", "se vende", "popular"), p_repuestos_usados),
        (("mejores clientes", "mejor cliente", "clientes que mas", "frecuente", "fiel"), p_mejores_clientes),
        (("cuanto tard", "cuanto dura", "tarda", "promedio", "tiempo", "rapid", "puntual"), p_tiempos),
        (("calificac", "califican", "calidad", "excelente", "retrabajo"), p_calificaciones),
        (("marca", "modelo", "categori", "gama", "clase de auto"), p_marcas),
    ],
    "mecanico": [
        (("atrasad", "vencid", "tarde", "limite"), m_atrasados),
        (("credit", "nivel", "punto", "fama", "subir", "maestro", "tecnico", "aprendiz"), m_creditos),
        (("mensaj", "bandeja", "peticion", "material", "envi", "llego"), m_mensajes),
        (("trabajo", "carro", "auto", "pendiente", "tengo", "asignad", "proyecto", "hacer", "lider"), m_trabajos),
        (("este mes", "termin", "he hecho", "llevo", "gane", "historial", "del mes"), m_historial),
    ],
    "auxiliar": [
        (("pedido", "camion", "camino", "proveedor", "llega", "producto"), a_pedidos),
        (("mensaj", "recepcion"), a_mensajes),
        (("tarea", "trabajo", "pendiente", "hacer", "traslad", "llevar", "traer", "tengo"), a_tareas),
    ],
}
POR_PLACA = {"personal": p_placa, "mecanico": m_placa, "auxiliar": a_placa}

# Cómo se escribe cada solicitud cuando el asistente pregunta «¿Es esto lo que busca?»
PREGUNTAS = {
    "p_listos": "¿Qué carros están listos?", "p_atrasados": "¿Hay trabajos atrasados?", "p_deudas": "¿Quién nos debe?",
    "p_caja": "¿Cómo va la caja hoy?", "p_inventario": "¿Qué repuestos se están acabando?",
    "p_mecanicos": "¿Qué mecánicos están libres?", "p_pedidos": "¿Qué pedidos vienen en camino?",
    "p_traslados": "¿Qué traslados tienen los auxiliares?", "p_bandeja": "¿Qué hay pendiente en la bandeja?",
    "p_taller": "¿Cuántos carros hay en el taller?", "p_resumen": "Dame un resumen general",
    "p_ingresos": "¿Cuánto se cobró este mes?", "p_mejor_mecanico": "¿Quién es el mejor mecánico?",
    "p_mayor_deuda": "¿Qué cliente debe más?", "p_repuestos_usados": "¿Qué repuestos se usan más?",
    "p_mejores_clientes": "¿Quiénes son los mejores clientes?", "p_tiempos": "¿Cuánto tarda una reparación?",
    "p_calificaciones": "¿Cómo van las calificaciones?", "p_marcas": "¿Qué marcas atendemos más?",
    "m_trabajos": "¿Qué trabajos tengo?", "m_atrasados": "¿Qué tengo vencido o atrasado?", "m_creditos": "¿Cuántos créditos tengo?",
    "m_mensajes": "¿Tengo mensajes?", "m_historial": "¿Cuántos trabajos he terminado este mes?",
    "a_tareas": "¿Qué tareas tengo?", "a_pedidos": "¿Qué pedidos vienen en camino?", "a_mensajes": "¿Tengo mensajes?",
}


def pregunta_guia(titulo: str) -> str:
    return f"¿Cómo hago para {titulo[0].lower()}{titulo[1:]}?"


def responder(con: sqlite3.Connection, usuario: dict, pregunta: str) -> dict:
    grupo = grupo_de(usuario)
    if grupo == "mecanico" and not usuario.get("mecanico_id"):
        return respuesta("Su cuenta de mecánico todavía no está vinculada a una ficha. Pídaselo a la administración.")
    texto = normalizar(pregunta)
    ampliado = ampliar(texto)
    sugerencias = SUGERENCIAS[grupo]
    nombre = usuario.get("nombre")
    if grupo == "mecanico":
        nombre = con.execute("SELECT nombre FROM mecanicos WHERE id = ?", (usuario["mecanico_id"],)).fetchone()[0]
    nombre = (nombre or usuario["username"]).split()[0]

    if not texto or re.fullmatch(r"(hola|buenas|buenos dias|buenas tardes|buenas noches|hey|ayuda|que puedes hacer|que sabes hacer|quien eres)( .*)?", texto) and len(texto.split()) <= 4:
        return respuesta(f"¡Hola, {nombre}! Soy Tuerquita, el asistente del taller. Pregúnteme por los datos del sistema o cómo hacer algo.",
                         sugerencias=sugerencias)
    if re.search(r"\b(gracias|muchas gracias|ok gracias|excelente|perfecto)\b", texto) and len(texto.split()) <= 4:
        return respuesta("¡Con gusto! Aquí estoy si necesita algo más.", sugerencias=sugerencias[:3])

    placa = PLACA.search(texto)
    if placa:
        return POR_PLACA[grupo](con, usuario, (placa.group(1) + placa.group(2)).upper())

    if PIDE_PASOS.search(texto):
        guias = [g for g in GUIAS[grupo] if usuario["rol"] == "administrador" or g[3] not in ("usuarios", "administracion", "proveedores", "planilla")]
        segura, candidatas = elegir([(g[0], g) for g in guias], ampliado)
        if segura:
            _, titulo, pasos, vista = candidatas[0]
            return respuesta(f"{titulo}:", [f"{i}. {p}" for i, p in enumerate(pasos, 1)], [("", vista)],
                             [s for s in sugerencias if s.startswith("¿Cómo") and normalizar(s) != texto][:2])
        if candidatas:
            return confirmar([pregunta_guia(g[1]) for g in candidatas])

    segura, candidatas = elegir(INTENCIONES[grupo], ampliado)
    if segura:
        resultado = candidatas[0](con, usuario)
        resultado["sugerencias"] = [s for s in sugerencias if normalizar(s) != texto][:3]
        return resultado
    if candidatas:
        return confirmar([PREGUNTAS[f.__name__] for f in candidatas])

    return respuesta("No entendí bien la pregunta. Pruebe con alguna de estas o escriba una placa (por ejemplo HCD-3456):",
                     sugerencias=sugerencias)
