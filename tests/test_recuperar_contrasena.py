from email import message_from_bytes, policy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import correo
from database import obtener_conexion
from main import app

MENSAJE = "Si la cuenta tiene un correo registrado, le llegará un código en unos minutos"


@pytest.fixture(scope="module")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def admin(cliente, entrar):
    return entrar(cliente, "admin")


def nueva_cuenta(cliente, admin, usuario, correo_cuenta="persona@correo.example") -> int:
    datos = {"username": usuario, "password": "vieja12345", "rol": "recepcion", "correo": correo_cuenta}
    r = cliente.post("/usuarios", json=datos, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def olvidar_espera(usuario):
    """Corre el reloj: como si el último código se hubiera pedido hace rato."""
    with obtener_conexion() as con:
        con.execute(
            "UPDATE recuperaciones SET creada = datetime(creada, '-2 minutes') "
            "WHERE usuario_id = (SELECT id FROM usuarios WHERE username = ?)", (usuario,))


def ultimo_correo() -> tuple[str, str]:
    """Para y código del último correo guardado en la carpeta de salida."""
    ruta = max(Path(correo.CARPETA_SALIENTES).glob("*.eml"))
    mensaje = message_from_bytes(ruta.read_bytes(), policy=policy.default)
    return mensaje["To"], mensaje["Subject"].split()[0]


def test_el_codigo_llega_al_correo_y_cambia_la_contrasena(cliente, admin, entrar):
    nueva_cuenta(cliente, admin, "olvidadiza", "olvidadiza@correo.example")
    r = cliente.post("/auth/recuperar", json={"username": "olvidadiza"})
    assert r.status_code == 200 and r.json()["mensaje"] == MENSAJE
    para, codigo = ultimo_correo()
    assert para == "olvidadiza@correo.example" and len(codigo) == 6 and codigo.isdigit()
    datos = {"username": "olvidadiza", "codigo": codigo, "password_nueva": "nueva12345"}
    assert cliente.post("/auth/restablecer", json=datos).status_code == 200
    entrar(cliente, "olvidadiza", "nueva12345")
    assert cliente.post("/auth/login", data={"username": "olvidadiza", "password": "vieja12345"}).status_code == 401
    # El código ya no sirve una segunda vez
    assert cliente.post("/auth/restablecer", json=datos).status_code == 400


def test_la_respuesta_no_revela_si_la_cuenta_existe(cliente, admin):
    nueva_cuenta(cliente, admin, "sincorreo", None)
    antes = len(list(Path(correo.CARPETA_SALIENTES).glob("*.eml")))
    for usuario in ("noexiste", "sincorreo"):
        r = cliente.post("/auth/recuperar", json={"username": usuario})
        assert r.status_code == 200 and r.json()["mensaje"] == MENSAJE
    assert len(list(Path(correo.CARPETA_SALIENTES).glob("*.eml"))) == antes
    datos = {"username": "noexiste", "codigo": "123456", "password_nueva": "nueva12345"}
    assert cliente.post("/auth/restablecer", json=datos).status_code == 400


def test_un_codigo_equivocado_muchas_veces_deja_de_servir(cliente, admin):
    nueva_cuenta(cliente, admin, "adivinador")
    cliente.post("/auth/recuperar", json={"username": "adivinador"})
    _, codigo = ultimo_correo()
    malo = f"{(int(codigo) + 1) % 1_000_000:06d}"
    for _ in range(5):
        r = cliente.post("/auth/restablecer", json={"username": "adivinador", "codigo": malo, "password_nueva": "nueva12345"})
        assert r.status_code == 400
    r = cliente.post("/auth/restablecer", json={"username": "adivinador", "codigo": codigo, "password_nueva": "nueva12345"})
    assert r.status_code == 400


def test_solo_vale_el_ultimo_codigo_y_hay_que_esperar_para_pedir_otro(cliente, admin):
    nueva_cuenta(cliente, admin, "repetidor")
    cliente.post("/auth/recuperar", json={"username": "repetidor"})
    _, primero = ultimo_correo()
    antes = len(list(Path(correo.CARPETA_SALIENTES).glob("*.eml")))
    cliente.post("/auth/recuperar", json={"username": "repetidor"})  # muy pronto: no se manda otro
    assert len(list(Path(correo.CARPETA_SALIENTES).glob("*.eml"))) == antes
    olvidar_espera("repetidor")
    cliente.post("/auth/recuperar", json={"username": "repetidor"})
    _, segundo = ultimo_correo()
    if segundo != primero:
        r = cliente.post("/auth/restablecer", json={"username": "repetidor", "codigo": primero, "password_nueva": "nueva12345"})
        assert r.status_code == 400
    r = cliente.post("/auth/restablecer", json={"username": "repetidor", "codigo": segundo, "password_nueva": "nueva12345"})
    assert r.status_code == 200


def test_el_codigo_vence(cliente, admin):
    nueva_cuenta(cliente, admin, "tardio")
    cliente.post("/auth/recuperar", json={"username": "tardio"})
    _, codigo = ultimo_correo()
    with obtener_conexion() as con:
        con.execute("UPDATE recuperaciones SET expira = datetime('now', 'localtime', '-1 minute') "
                    "WHERE usuario_id = (SELECT id FROM usuarios WHERE username = 'tardio')")
    r = cliente.post("/auth/restablecer", json={"username": "tardio", "codigo": codigo, "password_nueva": "nueva12345"})
    assert r.status_code == 400


def test_el_mecanico_usa_el_correo_de_su_ficha(cliente, admin):
    with obtener_conexion() as con:
        fila = con.execute("SELECT u.username, m.correo FROM usuarios u JOIN mecanicos m ON m.id = u.mecanico_id "
                           "WHERE m.correo IS NOT NULL AND u.correo IS NULL LIMIT 1").fetchone()
    cliente.post("/auth/recuperar", json={"username": fila["username"]})
    assert ultimo_correo()[0] == fila["correo"]


def test_la_administracion_cambia_el_correo_de_una_cuenta(cliente, admin, entrar):
    cuenta = nueva_cuenta(cliente, admin, "mudanza", None)
    assert cliente.put(f"/usuarios/{cuenta}/correo", json={"correo": "nuevo@correo.example"}, headers=admin).status_code == 200
    fila = next(u for u in cliente.get("/usuarios", headers=admin).json() if u["id"] == cuenta)
    assert fila["correo"] == "nuevo@correo.example"
    assert cliente.put(f"/usuarios/{cuenta}/correo", json={"correo": "no-es-correo"}, headers=admin).status_code in (400, 422)
    assert cliente.put(f"/usuarios/{cuenta}/correo", json={"correo": None}, headers=entrar(cliente, "recepcion")).status_code == 403
    assert cliente.put("/usuarios/99999/correo", json={"correo": None}, headers=admin).status_code == 404


@pytest.mark.parametrize("datos", [
    {"username": "x", "codigo": "123456", "password_nueva": "nueva12345"},
    {"username": "valido", "codigo": "12ab56", "password_nueva": "nueva12345"},
    {"username": "valido", "codigo": "123456", "password_nueva": "corta"},
])
def test_datos_invalidos_al_restablecer(cliente, datos):
    assert cliente.post("/auth/restablecer", json=datos).status_code in (400, 422)
