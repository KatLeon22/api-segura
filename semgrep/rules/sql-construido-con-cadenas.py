# Casos de prueba de la regla (semgrep --test semgrep/rules)


def fstring(conn, q):
    # ruleid: sql-construido-con-cadenas
    return conn.execute(f"SELECT * FROM documents WHERE title LIKE '%{q}%'").fetchall()


def concatenacion(conn, q):
    # ruleid: sql-construido-con-cadenas
    return conn.execute("SELECT * FROM documents WHERE title = '" + q + "'").fetchall()


def porcentaje(conn, q):
    # ruleid: sql-construido-con-cadenas
    return conn.execute("SELECT * FROM documents WHERE title = '%s'" % q).fetchall()


def variable_intermedia(conn, q):
    query = f"SELECT * FROM documents WHERE title = '{q}'"
    # ruleid: sql-construido-con-cadenas
    return conn.execute(query).fetchall()


def parametrizada(conn, q):
    # ok: sql-construido-con-cadenas
    return conn.execute("SELECT * FROM documents WHERE title LIKE ?", (f"%{q}%",)).fetchall()
