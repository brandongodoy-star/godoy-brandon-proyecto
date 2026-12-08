"""Protecciones para publicar: bloqueo por intentos, contraseñas fuertes, sesiones y encabezados."""

import os
import sqlite3
from itertools import count

import pytest
from fastapi.testclient import TestClient

import proteccion
import seguridad
from main import app

numeros = count(1)


@pytest.fixture(scope="module")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def admin(cliente, entrar):
    return entrar(cliente, "admin")


def cuenta(cliente, admin, password="Segura2026x"):
    usuario = f"protegido_{next(numeros)}"
    r = cliente.post("/usuarios", json={"username": usuario, "password": password, "rol": "recepcion"}, headers=admin)
    assert r.status_code == 201, r.text
    return usuario


def login(cliente, usuario, password):
    return cliente.post("/auth/login", data={"username": usuario, "password": password})


def borrar_intentos():
    con = sqlite3.connect(os.environ["TALLER_BD"])
    con.execute("DELETE FROM intentos_acceso")
    con.commit()
    con.close()


def test_se_bloquea_tras_cinco_fallos(cliente, admin):
    usuario = cuenta(cliente, admin)
    try:
        for _ in range(seguridad.MAX_INTENTOS):
            assert login(cliente, usuario, "Equivocada1").status_code == 401
        # Bloqueada: ni con la contraseña correcta entra
        bloqueado = login(cliente, usuario, "Segura2026x")
        assert bloqueado.status_code == 429 and "espere" in bloqueado.json()["detail"]
        assert bloqueado.headers["retry-after"] == str(seguridad.MINUTOS_BLOQUEO * 60)
    finally:
        borrar_intentos()
    assert login(cliente, usuario, "Segura2026x").status_code == 200


def test_entrar_bien_borra_los_fallos(cliente, admin):
    usuario = cuenta(cliente, admin)
    try:
        for _ in range(seguridad.MAX_INTENTOS - 1):
            login(cliente, usuario, "Equivocada1")
        assert login(cliente, usuario, "Segura2026x").status_code == 200
        for _ in range(seguridad.MAX_INTENTOS - 1):
            assert login(cliente, usuario, "Equivocada1").status_code == 401
    finally:
        borrar_intentos()


def test_cuenta_que_no_existe_responde_igual(cliente):
    r = login(cliente, "no_existe_nadie", "Cualquiera1")
    assert r.status_code == 401 and r.json()["detail"] == "Usuario o contraseña incorrectos"
    borrar_intentos()


@pytest.mark.parametrize("password", ["corta1", "sololetrasaqui", "1234567890"])
def test_contrasenas_debiles_no_se_aceptan(cliente, admin, password):
    r = cliente.post("/usuarios", json={"username": f"debil_{next(numeros)}", "password": password, "rol": "recepcion"}, headers=admin)
    assert r.status_code == 400


def test_al_cambiar_la_contrasena_se_cierran_las_otras_sesiones(cliente, admin, entrar):
    usuario = cuenta(cliente, admin)
    otra_sesion = entrar(cliente, usuario, "Segura2026x")
    esta = entrar(cliente, usuario, "Segura2026x")
    debil = {"password_actual": "Segura2026x", "password_nueva": "abcdefgh"}
    assert cliente.post("/auth/cambiar-password", json=debil, headers=esta).status_code == 400
    r = cliente.post("/auth/cambiar-password", json={**debil, "password_nueva": "Nueva2026xy"}, headers=esta)
    assert r.status_code == 200, r.text
    assert cliente.get("/auth/yo", headers=otra_sesion).status_code == 401
    nuevo = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert cliente.get("/auth/yo", headers=nuevo).json()["username"] == usuario


def test_token_sin_huella_no_sirve(cliente):
    import jwt
    from datetime import datetime, timedelta, timezone

    viejo = jwt.encode({"sub": "admin", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
                       seguridad.CLAVE_SECRETA, algorithm=seguridad.ALGORITMO)
    assert cliente.get("/auth/yo", headers={"Authorization": f"Bearer {viejo}"}).status_code == 401


def test_encabezados_de_seguridad(cliente, admin):
    pagina = cliente.get("/")
    for encabezado in ("content-security-policy", "x-content-type-options", "x-frame-options", "referrer-policy", "permissions-policy"):
        assert encabezado in pagina.headers, encabezado
    assert "script-src 'self'" in pagina.headers["content-security-policy"]
    assert pagina.headers["cache-control"] == "no-cache"
    # La página no trae scripts escritos adentro: la CSP no los dejaría correr
    assert "<script>" not in pagina.text and '<script src="/tema.js' in pagina.text
    datos = cliente.get("/clientes", headers=admin)
    assert datos.headers["cache-control"] == "no-store"
    assert "strict-transport-security" not in datos.headers
    seguro = cliente.get("/clientes", headers={**admin, "X-Forwarded-Proto": "https"})
    assert "max-age" in seguro.headers["strict-transport-security"]
    assert "content-security-policy" not in cliente.get("/docs").headers


def test_produccion_no_arranca_con_contrasenas_del_repositorio(monkeypatch):
    monkeypatch.setattr(proteccion, "PRODUCCION", True)
    # En las pruebas las cuentas iniciales siguen con su contraseña de fábrica
    with pytest.raises(RuntimeError, match="contraseña inicial"):
        proteccion.revisar_antes_de_publicar()
    monkeypatch.setattr(seguridad, "CUENTAS_INICIALES", ())
    monkeypatch.setattr(seguridad, "CLAVE_SECRETA", "corta")
    with pytest.raises(RuntimeError, match="32 caracteres"):
        proteccion.revisar_antes_de_publicar()
    monkeypatch.setattr(seguridad, "CLAVE_SECRETA", "x" * 40)
    proteccion.revisar_antes_de_publicar()
    monkeypatch.setattr(proteccion, "PRODUCCION", False)
