"""Tuerquita con IA: se prueba con un cliente falso, nunca con la API real."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import ia
from database import obtener_conexion
from main import app
from seguridad import buscar_usuario


@pytest.fixture(scope="module", autouse=True)
def base():
    with TestClient(app):  # crea la base de prueba con sus datos
        yield


def usuario(username):
    datos = buscar_usuario(username)
    datos.pop("password_hash")
    return datos


def texto(t):
    return SimpleNamespace(type="text", text=t)


def herramienta(nombre, entrada=None, id_="h1"):
    return SimpleNamespace(type="tool_use", name=nombre, input=entrada or {}, id=id_)


class ClienteFalso:
    """Imita client.beta.messages.create: devuelve las respuestas preparadas en orden y guarda lo que recibió."""

    def __init__(self, *respuestas, error=None):
        self.respuestas = list(respuestas)
        self.llamadas = []
        self.error = error
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.crear))

    def crear(self, **datos):
        self.llamadas.append({**datos, "messages": list(datos["messages"])})
        if self.error:
            raise self.error
        contenido, motivo = self.respuestas.pop(0)
        return SimpleNamespace(content=contenido, stop_reason=motivo)


def preguntar(username, pregunta, cliente, historial=None):
    with obtener_conexion() as con:
        return ia.responder_con_ia(con, usuario(username), pregunta, historial, cliente=cliente)


def test_sin_clave_responde_el_asistente_basico(monkeypatch):
    monkeypatch.setattr(ia, "crear_cliente", lambda: None)
    r = preguntar("recepcion", "¿Qué carros están listos?", None)
    assert r["ia"] is False and "ordenes" in [a["vista"] for a in r["acciones"]]


def test_usa_las_consultas_y_responde_con_su_texto():
    falso = ClienteFalso(([herramienta("p_listos")], "tool_use"), ([texto("Hay autos listos para entregar.")], "end_turn"))
    r = preguntar("recepcion", "oye cuales ya se pueden ir", falso)
    assert r == {**r, "ia": True, "texto": "Hay autos listos para entregar."}
    assert "ordenes" in [a["vista"] for a in r["acciones"]] and r["sugerencias"]
    # La segunda llamada lleva el resultado de la consulta
    resultado = falso.llamadas[1]["messages"][-1]["content"][0]
    assert resultado["type"] == "tool_result" and resultado["tool_use_id"] == "h1" and "is_error" not in resultado
    assert falso.llamadas[0]["model"] == "claude-opus-5-5"


def test_cada_rol_solo_recibe_sus_consultas():
    falso = ClienteFalso(([texto("Listo.")], "end_turn"))
    preguntar("mecanico", "que tengo pendiente", falso)
    nombres = {h["name"] for h in falso.llamadas[0]["tools"]}
    assert "m_trabajos" in nombres and not any(n.startswith("p_") for n in nombres)
    # Si la IA pide una consulta de otro rol, se le niega
    falso = ClienteFalso(([herramienta("p_deudas")], "tool_use"), ([texto("No tengo ese dato.")], "end_turn"))
    preguntar("mecanico", "quien debe plata", falso)
    negado = falso.llamadas[1]["messages"][-1]["content"][0]
    assert negado["is_error"] is True and "L " not in negado["content"]


def test_guias_y_placa_invalida():
    falso = ClienteFalso(([herramienta("guia", {"tema": "Cerrar la caja"}, "a"), herramienta("buscar_placa", {"placa": "xx"}, "b")], "tool_use"),
                         ([texto("Así se cierra la caja.")], "end_turn"))
    r = preguntar("recepcion", "como cierro y cual es la placa xx", falso)
    guia, placa = falso.llamadas[1]["messages"][-1]["content"]
    assert "1. Vaya a Cierre de caja." in guia["content"] and placa["is_error"] is True
    assert "caja" in [a["vista"] for a in r["acciones"]]


def test_envia_la_conversacion_anterior():
    falso = ClienteFalso(([texto("Sí, ese mismo.")], "end_turn"))
    historial = [{"rol": "tuerquita", "texto": "hola"}, {"rol": "usuario", "texto": "¿y el BMW?"},
                 {"rol": "tuerquita", "texto": "Está en reparación."}]
    preguntar("recepcion", "¿cuándo estará?", falso, historial)
    mensajes = falso.llamadas[0]["messages"]
    assert [m["role"] for m in mensajes] == ["user", "assistant", "user"] and mensajes[-1]["content"] == "¿cuándo estará?"


def test_si_falla_la_ia_responde_el_basico():
    r = preguntar("recepcion", "¿Quién nos debe?", ClienteFalso(error=RuntimeError("sin internet")))
    assert r["ia"] is False and "cobros" in [a["vista"] for a in r["acciones"]]
    r = preguntar("recepcion", "¿Quién nos debe?", ClienteFalso(([], "refusal")))
    assert r["ia"] is False


def test_los_saludos_no_gastan_ia():
    falso = ClienteFalso()
    r = preguntar("recepcion", "Hola", falso)
    assert r["texto"].startswith("¡Hola") and not falso.llamadas


def test_endpoint_acepta_historial(entrar):
    with TestClient(app) as c:
        encabezado = entrar(c, "recepcion")
        r = c.post("/asistente", json={"pregunta": "¿Quién nos debe?", "historial": [{"rol": "usuario", "texto": "hola"}]},
                   headers=encabezado)
        assert r.status_code == 200 and r.json()["ia"] is False
        assert c.post("/asistente", json={"pregunta": "x", "historial": [{"rol": "otro", "texto": "x"}]},
                      headers=encabezado).status_code == 400
