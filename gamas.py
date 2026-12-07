"""Gama de cada vehículo: baja, media o de lujo, calculada sola con sus datos.

Se parte de la marca (las marcas de lujo siempre son de gama alta), luego el modelo (una
Land Cruiser no es lo mismo que un Yaris), y al final se ajusta por la clase de auto y los
años que tiene. En la base se guarda con las claves de siempre: estandar, premium y lujo.
"""

import unicodedata
from datetime import date

GAMAS = ("estandar", "premium", "lujo")

# Marcas cuyo vehículo, de cualquier modelo, ya es de gama de lujo
MARCAS_LUJO = {
    "porsche", "ferrari", "lamborghini", "maserati", "bentley", "rolls royce", "aston martin",
    "mclaren", "land rover", "range rover", "jaguar", "mercedes benz", "mercedes", "bmw", "audi",
    "lexus", "volvo", "tesla", "genesis", "cadillac", "lincoln", "infiniti", "acura", "alfa romeo",
    "polestar", "lucid", "rivian",
}

# Modelos de marcas comunes que suben de gama. Se buscan dentro del nombre del modelo.
MODELOS_LUJO = {
    "land cruiser", "prado", "sequoia", "patrol", "armada", "escalade", "corvette", "gt r", "gtr",
    "raptor", "denali", "suburban", "supra",
}
MODELOS_MEDIA = {
    # Camionetas (pickups)
    "hilux", "tacoma", "tundra", "frontier", "navara", "ranger", "f 150", "f150", "silverado",
    "sierra", "ram", "l200", "triton", "d max", "dmax", "colorado", "amarok", "titan", "gladiator",
    # Camionetas familiares (SUV)
    "rav4", "rav 4", "fortuner", "4runner", "highlander", "cr v", "crv", "pilot", "hr v", "hrv",
    "tucson", "santa fe", "palisade", "sportage", "sorento", "telluride", "x trail", "xtrail",
    "pathfinder", "murano", "explorer", "expedition", "bronco", "escape", "edge", "grand cherokee",
    "wrangler", "cherokee", "cx 5", "cx5", "cx 9", "cx9", "cx 30", "outlander", "montero", "pajero",
    "forester", "outback", "tahoe", "traverse", "equinox", "blazer", "tiguan", "touareg", "trailblazer",
    # Sedanes medianos y deportivos
    "camry", "accord", "mazda 6", "mazda6", "passat", "sonata", "k5", "optima", "altima", "mustang",
    "camaro", "charger", "challenger", "civic type r", "wrx",
}

# Más años de estos y el vehículo baja un escalón (los de marca de lujo nunca bajan de gama media)
ANIOS_PARA_BAJAR = 15
NOMBRE_CLASE = {
    "mecanica": "mecánico",
    "automatica": "automático",
    "semiautomatica": "semiautomático",
    "hibrida": "híbrido",
    "electrica": "eléctrico",
}


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes y con guiones o puntos como espacios: «Mercedes-Benz» → «mercedes benz»."""
    sin_tildes = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    limpio = "".join(c if c.isalnum() else " " for c in sin_tildes.lower())
    return " ".join(limpio.split())


def _contiene(texto: str, nombres: set[str]) -> bool:
    """Si alguno de los nombres aparece como palabra (o frase) completa dentro del texto."""
    rodeado = f" {texto} "
    return any(f" {nombre} " in rodeado for nombre in nombres)


def clasificar(marca: str, modelo: str, anio: int, transmision: str = "mecanica", hoy: date | None = None) -> dict:
    """Gama del vehículo y los motivos, en el orden en que se aplicaron."""
    marca_n, modelo_n = normalizar(marca), normalizar(modelo)
    motivos = []
    marca_de_lujo = _contiene(marca_n, MARCAS_LUJO)
    if marca_de_lujo:
        nivel = 2
        motivos.append("Marca de lujo")
    elif _contiene(modelo_n, MODELOS_LUJO):
        nivel = 2
        motivos.append("Modelo de gama alta")
    elif _contiene(modelo_n, MODELOS_MEDIA):
        nivel = 1
        motivos.append("Camioneta o modelo de gama media")
    else:
        nivel = 0
        motivos.append("Modelo de uso común")

    # Un eléctrico o híbrido de modelo común vale más y su reparación pide más cuidado
    if transmision in ("electrica", "hibrida") and nivel == 0:
        nivel += 1
        motivos.append(f"Es {NOMBRE_CLASE[transmision]}: sube un escalón")

    antiguedad = (hoy or date.today()).year - anio
    minimo = 1 if marca_de_lujo else 0
    if antiguedad > ANIOS_PARA_BAJAR and nivel > minimo:
        nivel -= 1
        motivos.append(f"Tiene {antiguedad} años: baja un escalón")

    return {"categoria": GAMAS[nivel], "motivos": motivos}
