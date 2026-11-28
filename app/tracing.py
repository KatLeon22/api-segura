"""Instrumentación local (trazas estructuradas) para documentar el recorrido de una
solicitud: entrada HTTP -> autenticación -> autorización -> consulta a la BD.

NO es una solución IAST: solo registra eventos con un identificador de solicitud.
"""
import contextvars
import json
import logging
import time

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

logger = logging.getLogger("api.trace")


def trace(event: str, **fields) -> None:
    """Emite una línea JSON con el id de la solicitud en curso."""
    payload = {"ts": round(time.time(), 3), "request_id": request_id_var.get(), "event": event}
    payload.update(fields)
    logger.info(json.dumps(payload, ensure_ascii=False, default=str))
