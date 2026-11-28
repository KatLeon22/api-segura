import os
import pathlib
import sys

# Agrega la raíz del proyecto al path para que pytest encuentre el paquete "app"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

os.environ.setdefault("APP_DB_PATH", ":memory:")
os.environ.setdefault("APP_JWT_SECRET", "secreto-solo-para-pruebas-automatizadas-0123456789")

import pytest  # noqa: E402

from app.db import SEED_USERS  # noqa: E402

PASSWORDS = {u: pw for u, pw, _ in SEED_USERS}


@pytest.fixture()
def client(tmp_path):
    from fastapi.testclient import TestClient

    from app.main import create_app

    return TestClient(create_app(str(tmp_path / "test.db")))


def login(client, username: str) -> dict:
    r = client.post("/auth/login", json={"username": username, "password": PASSWORDS[username]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def alice(client):
    return login(client, "alice")


@pytest.fixture()
def bob(client):
    return login(client, "bob")


@pytest.fixture()
def admin(client):
    return login(client, "admin")


@pytest.fixture()
def alice_doc_id(client, alice):
    """Id de un documento que pertenece a alice (obtenido por la API, no supuesto)."""
    docs = client.get("/documents", headers=alice).json()
    assert docs, "alice debería tener documentos semilla"
    return docs[0]["id"]


@pytest.fixture()
def bob_doc_id(client, bob):
    return client.get("/documents", headers=bob).json()[0]["id"]
