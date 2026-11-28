# Casos de prueba de la regla (semgrep --test semgrep/rules)


def vulnerable(conn, doc_id):
    # ruleid: bola-consulta-documento-sin-propietario
    return conn.execute("SELECT id, title, content FROM documents WHERE id = ?", (doc_id,)).fetchone()


def vulnerable_select_all(conn, doc_id):
    # ruleid: bola-consulta-documento-sin-propietario
    return conn.execute("select * from documents where id=?", (doc_id,)).fetchone()


def seguro(conn, doc_id, owner_id):
    # ok: bola-consulta-documento-sin-propietario
    return conn.execute(
        "SELECT id, title FROM documents WHERE id = ? AND owner_id = ?", (doc_id, owner_id)
    ).fetchone()


def seguro_otra_tabla(conn, user_id):
    # ok: bola-consulta-documento-sin-propietario
    return conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()


def seguro_solo_propietario(conn, doc_id):
    # ok: bola-consulta-documento-sin-propietario
    return conn.execute("SELECT owner_id FROM documents WHERE id = ?", (doc_id,)).fetchone()
