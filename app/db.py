"""Persistencia SQLite (biblioteca estándar) y datos ficticios de laboratorio."""
import os
import sqlite3

from app.security import hash_password

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'admin'))
);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    classification TEXT NOT NULL
);
"""

# Identidades de prueba ficticias (solo laboratorio). Pueden sobrescribirse por entorno.
SEED_USERS = [
    ("alice", os.getenv("LAB_ALICE_PASSWORD", "Alice-Lab-2026!"), "user"),
    ("bob", os.getenv("LAB_BOB_PASSWORD", "Bob-Lab-2026!"), "user"),
    ("admin", os.getenv("LAB_ADMIN_PASSWORD", "Admin-Lab-2026!"), "admin"),
]

SEED_DOCS = [
    ("alice", "Plan de vacaciones del equipo", "Calendario interno Q1", "interno"),
    ("alice", "Salarios 2026 (ficticio)", "Datos confidenciales de prueba", "confidencial"),
    ("bob", "Inventario de laptops", "Listado de equipos asignados", "interno"),
]


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        ids = {}
        for username, password, role in SEED_USERS:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, hash_password(password), role),
            )
            ids[username] = cur.lastrowid
        for owner, title, content, classification in SEED_DOCS:
            conn.execute(
                "INSERT INTO documents (owner_id, title, content, classification) VALUES (?, ?, ?, ?)",
                (ids[owner], title, content, classification),
            )
    conn.commit()
