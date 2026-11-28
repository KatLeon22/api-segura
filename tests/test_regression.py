"""Pruebas de regresión de los defectos corregidos (3.4).
Cada defecto tiene una prueba NEGATIVA (el abuso ya no es posible) y una POSITIVA
(el uso legítimo se conserva)."""

# ---------- DEF-01: BOLA/IDOR en GET /documents/{id} ----------

def test_def01_negativa_enumeracion_de_ids_no_expone_documentos_ajenos(client, bob):
    """bob recorre ids 1..20: solo debe obtener 200 en documentos cuyo owner_id es él."""
    bob_id = client.get("/me", headers=bob).json()["id"]
    for doc_id in range(1, 21):
        r = client.get(f"/documents/{doc_id}", headers=bob)
        assert r.status_code in (200, 404)
        if r.status_code == 200:
            assert r.json()["owner_id"] == bob_id


def test_def01_positiva_propietario_conserva_acceso(client, alice):
    for doc in client.get("/documents", headers=alice).json():
        assert client.get(f"/documents/{doc['id']}", headers=alice).status_code == 200


# ---------- DEF-02: Inyección SQL en GET /documents/search ----------

PAYLOADS = [
    "%' OR 1=1 --",
    "x' UNION SELECT id, id, username, password_hash, role FROM users --",
    "'; DROP TABLE documents; --",
]


def test_def02_negativa_cargas_de_inyeccion_rechazadas(client, bob):
    for payload in PAYLOADS:
        r = client.get("/documents/search", params={"q": payload}, headers=bob)
        assert r.status_code == 422, payload
        assert "pbkdf2_sha256" not in r.text


def test_def02_negativa_defensa_en_profundidad_capa_datos(client):
    """Aunque se omitiera la validación HTTP, la consulta parametrizada trata la carga como
    texto literal: no devuelve documentos de otros usuarios ni hashes."""
    from app import repository

    conn = client.app.state.conn
    rows = repository.search_documents_for_owner(conn, 2, "%' OR 1=1 --")
    assert rows == []


def test_def02_positiva_busqueda_legitima(client, alice):
    r = client.get("/documents/search", params={"q": "Plan"}, headers=alice)
    assert r.status_code == 200
    assert [d["title"] for d in r.json()] == ["Plan de vacaciones del equipo"]
