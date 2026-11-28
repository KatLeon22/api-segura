"""Acceso a datos. Todas las consultas son parametrizadas (ASVS 1.2.4) y las lecturas
de documentos se acotan por propietario en la propia consulta (ASVS 8.2.2)."""
import sqlite3

from app.tracing import trace


def get_user_by_username(conn: sqlite3.Connection, username: str):
    return conn.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?", (username,)
    ).fetchone()


def get_user_by_id(conn: sqlite3.Connection, user_id: int):
    return conn.execute("SELECT id, username, role FROM users WHERE id = ?", (user_id,)).fetchone()


def list_users(conn: sqlite3.Connection):
    return conn.execute("SELECT id, username, role FROM users ORDER BY id").fetchall()


def list_documents_for_owner(conn: sqlite3.Connection, owner_id: int):
    trace("db.query", op="list_documents_for_owner", owner_id=owner_id)
    return conn.execute(
        "SELECT id, owner_id, title, content, classification FROM documents "
        "WHERE owner_id = ? ORDER BY id",
        (owner_id,),
    ).fetchall()


def get_document_for_owner(conn: sqlite3.Connection, doc_id: int, owner_id: int):
    """CORRECCIÓN BOLA: el filtro por propietario forma parte de la consulta."""
    trace("db.query", op="get_document_for_owner", doc_id=doc_id, owner_id=owner_id)
    return conn.execute(
        "SELECT id, owner_id, title, content, classification FROM documents "
        "WHERE id = ? AND owner_id = ?",
        (doc_id, owner_id),
    ).fetchone()


def get_document_owner(conn: sqlite3.Connection, doc_id: int):
    """Solo devuelve el propietario (para decidir eliminación por administrador)."""
    row = conn.execute("SELECT owner_id FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return row["owner_id"] if row else None


def search_documents_for_owner(conn: sqlite3.Connection, owner_id: int, q: str):
    """CORRECCIÓN SQLi: el término de búsqueda viaja como parámetro, nunca como SQL."""
    trace("db.query", op="search_documents_for_owner", owner_id=owner_id, q_len=len(q))
    return conn.execute(
        "SELECT id, owner_id, title, content, classification FROM documents "
        "WHERE owner_id = ? AND title LIKE ? ORDER BY id",
        (owner_id, f"%{q}%"),
    ).fetchall()


def create_document(conn: sqlite3.Connection, owner_id: int, title: str, content: str, classification: str) -> int:
    cur = conn.execute(
        "INSERT INTO documents (owner_id, title, content, classification) VALUES (?, ?, ?, ?)",
        (owner_id, title, content, classification),
    )
    conn.commit()
    return cur.lastrowid


def delete_document(conn: sqlite3.Connection, doc_id: int) -> None:
    trace("db.query", op="delete_document", doc_id=doc_id)
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
