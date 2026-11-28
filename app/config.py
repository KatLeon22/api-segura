"""Configuración leída de variables de entorno (sin secretos en el código)."""
import logging
import os
import secrets

log = logging.getLogger("api")

APP_ENV = os.getenv("APP_ENV", "development")
DB_PATH = os.getenv("APP_DB_PATH", "app.db")
JWT_ALGORITHM = "HS256"            # lista blanca de un único algoritmo (ASVS 9.1.1)
JWT_ISSUER = "api-recursos-umg"
JWT_AUDIENCE = "api-recursos"
TOKEN_TTL_MINUTES = int(os.getenv("APP_TOKEN_TTL_MINUTES", "30"))  # ASVS 9.2.1

_secret = os.getenv("APP_JWT_SECRET")
if not _secret:
    if APP_ENV == "production":
        raise RuntimeError("APP_JWT_SECRET es obligatorio en producción")
    _secret = secrets.token_urlsafe(48)
    log.warning("APP_JWT_SECRET no definido: se generó uno aleatorio (solo laboratorio)")
JWT_SECRET = _secret
