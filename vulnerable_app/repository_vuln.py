# ⚠️ VERSIÓN DELIBERADAMENTE VULNERABLE - SOLO LABORATORIO AISLADO ⚠️
# Conserva los dos defectos confirmados (antes de la remediación) para la comparación antes/después.
import sqlite3


def get_document_by_id(conn: sqlite3.Connection, doc_id: int):
    # DEFECTO 1 (BOLA/IDOR, CWE-639): la consulta NO filtra por propietario.
    return conn.execute(
        "SELECT id, owner_id, title, content, classification FROM documents WHERE id = ?",
        (doc_id,),
    ).fetchone()


def search_documents(conn: sqlite3.Connection, owner_id: int, q: str):
    # DEFECTO 2 (Inyección SQL, CWE-89): el término se concatena dentro del SQL.
    return conn.execute(
        f"SELECT id, owner_id, title, content, classification FROM documents "
        f"WHERE owner_id = {owner_id} AND title LIKE '%{q}%' ORDER BY id"
    ).fetchall()
