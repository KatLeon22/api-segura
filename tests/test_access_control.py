"""Pruebas automatizadas exigidas en 3.3 b). Cada prueba declara: entrada, resultado
esperado y aserciones objetivas (código HTTP + contenido)."""
import jwt

from app import config


def test_01_acceso_legitimo_a_recurso_propio(client, alice, alice_doc_id):
    """Entrada: alice (token válido) pide su propio documento.
    Esperado: 200 y owner_id del documento == id de alice."""
    me = client.get("/me", headers=alice).json()
    r = client.get(f"/documents/{alice_doc_id}", headers=alice)
    assert r.status_code == 200
    assert r.json()["id"] == alice_doc_id
    assert r.json()["owner_id"] == me["id"]


def test_02_denegacion_de_recurso_ajeno_BOLA(client, bob, alice_doc_id):
    """Entrada: bob (token válido) pide el documento de alice.
    Esperado: 404 y la respuesta NO contiene datos del documento."""
    r = client.get(f"/documents/{alice_doc_id}", headers=bob)
    assert r.status_code == 404
    assert "content" not in r.json()
    assert "title" not in r.json()


def test_03_solicitud_sin_autenticacion(client, alice_doc_id):
    """Entrada: sin cabecera Authorization / token manipulado / token expirado.
    Esperado: 401 con WWW-Authenticate: Bearer en los tres casos."""
    r = client.get(f"/documents/{alice_doc_id}")
    assert r.status_code == 401
    assert r.headers.get("www-authenticate") == "Bearer"

    forged = jwt.encode({"sub": "1", "role": "admin"}, "clave-incorrecta", algorithm="HS256")
    r = client.get("/documents", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401

    expired = jwt.encode(
        {"sub": "1", "iss": config.JWT_ISSUER, "aud": config.JWT_AUDIENCE, "iat": 1, "exp": 2},
        config.JWT_SECRET,
        algorithm="HS256",
    )
    r = client.get("/documents", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401


def test_04_validacion_de_entrada_inesperada(client, alice):
    """Entrada: búsqueda con carga de inyección SQL, clasificación fuera del catálogo,
    título demasiado largo y campo extra 'owner_id'.
    Esperado: 422 en todos los casos (validación positiva)."""
    r = client.get("/documents/search", params={"q": "%' OR 1=1 --"}, headers=alice)
    assert r.status_code == 422
    bad_class = {"title": "x", "content": "y", "classification": "secreto"}
    assert client.post("/documents", json=bad_class, headers=alice).status_code == 422
    too_long = {"title": "A" * 101, "content": "y", "classification": "interno"}
    assert client.post("/documents", json=too_long, headers=alice).status_code == 422
    mass_assign = {"title": "x", "content": "y", "classification": "interno", "owner_id": 2}
    assert client.post("/documents", json=mass_assign, headers=alice).status_code == 422


def test_05_restriccion_por_rol(client, alice, admin):
    """Entrada: GET /admin/users con rol 'user' y con rol 'admin'.
    Esperado: 403 para user; 200 y lista de 3 usuarios para admin."""
    assert client.get("/admin/users", headers=alice).status_code == 403
    r = client.get("/admin/users", headers=admin)
    assert r.status_code == 200
    assert {u["username"] for u in r.json()} == {"alice", "bob", "admin"}


def test_06_regla_de_negocio_eliminacion(client, alice, bob, admin, alice_doc_id, bob_doc_id):
    """Entrada: bob intenta borrar un documento de alice; admin borra uno de bob.
    Esperado: 404 para bob (y el documento sigue existiendo); 204 para admin."""
    assert client.delete(f"/documents/{alice_doc_id}", headers=bob).status_code == 404
    assert client.get(f"/documents/{alice_doc_id}", headers=alice).status_code == 200
    assert client.delete(f"/documents/{bob_doc_id}", headers=admin).status_code == 204
    assert client.get(f"/documents/{bob_doc_id}", headers=bob).status_code == 404


def test_07_cabeceras_de_seguridad(client):
    """Esperado: cabeceras defensivas presentes en cualquier respuesta."""
    r = client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store"
