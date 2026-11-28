"""Reglas de autorización (función y dato) en un único punto, sin dependencias de FastAPI
para que se puedan probar de forma aislada. Política: denegar por defecto.

Matriz (ASVS 8.1.1):
  - Leer/buscar/listar documento: solo el propietario.
  - Eliminar documento: propietario o rol admin.
  - Listar usuarios (/admin/users): solo rol admin.
"""
from dataclasses import dataclass

from app.tracing import trace


@dataclass(frozen=True)
class Principal:
    user_id: int
    username: str
    role: str


def is_admin(p: Principal) -> bool:
    return p.role == "admin"


def can_list_users(p: Principal) -> bool:
    decision = is_admin(p)
    trace("authz.decision", action="list_users", user_id=p.user_id, role=p.role, allowed=decision)
    return decision


def can_delete_document(p: Principal, owner_id: int | None) -> bool:
    if owner_id is None:
        decision = False
    else:
        decision = owner_id == p.user_id or is_admin(p)
    trace("authz.decision", action="delete_document", user_id=p.user_id, owner_id=owner_id, allowed=decision)
    return decision
