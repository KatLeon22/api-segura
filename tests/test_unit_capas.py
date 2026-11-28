"""Pruebas unitarias de las capas sin HTTP (seguridad, autorización, datos)."""
import jwt
import pytest

from app import authz, config, db, repository
from app.security import create_token, decode_token, hash_password, verify_password


@pytest.fixture()
def conn():
    c = db.connect(":memory:")
    db.init_db(c)
    return c


def test_hash_no_reversible_y_verificable():
    h = hash_password("Clave-Segura-1")
    assert h.startswith("pbkdf2_sha256$600000$")
    assert verify_password("Clave-Segura-1", h)
    assert not verify_password("otra", h)


def test_token_rechaza_algoritmo_none():
    unsigned = jwt.encode({"sub": "1", "iss": config.JWT_ISSUER, "aud": config.JWT_AUDIENCE,
                           "iat": 1, "exp": 9999999999}, key=None, algorithm="none")
    with pytest.raises(jwt.PyJWTError):
        decode_token(unsigned)


def test_token_valido_contiene_claims_obligatorios():
    claims = decode_token(create_token(1, "alice", "user"))
    assert claims["sub"] == "1" and claims["aud"] == config.JWT_AUDIENCE and "exp" in claims


def test_repositorio_acota_por_propietario(conn):
    alice = repository.get_user_by_username(conn, "alice")["id"]
    bob = repository.get_user_by_username(conn, "bob")["id"]
    alice_doc = repository.list_documents_for_owner(conn, alice)[0]["id"]
    assert repository.get_document_for_owner(conn, alice_doc, alice) is not None
    assert repository.get_document_for_owner(conn, alice_doc, bob) is None


def test_repositorio_busqueda_parametrizada(conn):
    bob = repository.get_user_by_username(conn, "bob")["id"]
    assert repository.search_documents_for_owner(conn, bob, "%' OR 1=1 --") == []


def test_authz_eliminacion():
    owner = authz.Principal(1, "alice", "user")
    other = authz.Principal(2, "bob", "user")
    adm = authz.Principal(3, "admin", "admin")
    assert authz.can_delete_document(owner, 1)
    assert not authz.can_delete_document(other, 1)
    assert authz.can_delete_document(adm, 1)
    assert not authz.can_delete_document(adm, None)
    assert not authz.can_list_users(owner) and authz.can_list_users(adm)
