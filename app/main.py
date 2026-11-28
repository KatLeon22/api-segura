"""API REST de recursos internos - versión CORREGIDA.

Ejecutar:  uvicorn app.main:app --host 127.0.0.1 --port 8000
"""
import logging
import sqlite3
import uuid

import jwt
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import authz, config, db, repository
from app.models import SEARCH_PATTERN, DocumentIn, DocumentOut, LoginIn, TokenOut, UserOut
from app.security import create_token, decode_token, verify_password
from app.tracing import request_id_var, trace

logging.basicConfig(level=logging.INFO, format="%(message)s")

bearer = HTTPBearer(auto_error=False)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
}


def create_app(db_path: str | None = None) -> FastAPI:
    is_prod = config.APP_ENV == "production"
    application = FastAPI(
        title="API de Recursos Internos (corregida)",
        version="1.1.0",
        docs_url=None if is_prod else "/docs",
        redoc_url=None,
    )
    conn = db.connect(db_path or config.DB_PATH)
    db.init_db(conn)
    application.state.conn = conn

    @application.middleware("http")
    async def tracing_and_headers(request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        if not rid.isalnum() or len(rid) > 32:  # no confiar en valores arbitrarios del cliente
            rid = uuid.uuid4().hex[:12]
        token = request_id_var.set(rid)
        trace("http.request.start", method=request.method, path=request.url.path)
        try:
            response = await call_next(request)
            trace("http.request.end", status=response.status_code)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = rid
        for k, v in SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        return response

    def get_conn(request: Request) -> sqlite3.Connection:
        return request.app.state.conn

    def current_principal(
        creds: HTTPAuthorizationCredentials | None = Depends(bearer),
        conn: sqlite3.Connection = Depends(get_conn),
    ) -> authz.Principal:
        unauthorized = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
            headers={"WWW-Authenticate": "Bearer"},
        )
        if creds is None or creds.scheme.lower() != "bearer":
            trace("authn.result", ok=False, reason="missing_token")
            raise unauthorized
        try:
            claims = decode_token(creds.credentials)
        except jwt.PyJWTError as exc:
            trace("authn.result", ok=False, reason=type(exc).__name__)
            raise unauthorized
        user = repository.get_user_by_id(conn, int(claims["sub"]))
        if user is None:
            trace("authn.result", ok=False, reason="unknown_user")
            raise unauthorized
        # El rol se toma de la BD, no del token: un token antiguo no conserva privilegios revocados.
        principal = authz.Principal(user_id=user["id"], username=user["username"], role=user["role"])
        trace("authn.result", ok=True, user_id=principal.user_id, role=principal.role)
        return principal

    @application.get("/")
    def root():
        return {"service": "api-recursos", "health": "/health", "openapi": "/openapi.json"}

    @application.get("/health")
    def health():
        return {"status": "ok"}

    @application.post("/auth/login", response_model=TokenOut)
    def login(body: LoginIn, conn: sqlite3.Connection = Depends(get_conn)):
        user = repository.get_user_by_username(conn, body.username)
        if user is None or not verify_password(body.password, user["password_hash"]):
            trace("authn.login", ok=False)
            # Mensaje genérico: no revela si el usuario existe.
            raise HTTPException(status_code=401, detail="Credenciales inválidas")
        trace("authn.login", ok=True, user_id=user["id"])
        return TokenOut(access_token=create_token(user["id"], user["username"], user["role"]))

    @application.get("/me", response_model=UserOut)
    def me(p: authz.Principal = Depends(current_principal)):
        return UserOut(id=p.user_id, username=p.username, role=p.role)

    @application.get("/documents", response_model=list[DocumentOut])
    def list_documents(p: authz.Principal = Depends(current_principal), conn=Depends(get_conn)):
        return [dict(r) for r in repository.list_documents_for_owner(conn, p.user_id)]

    @application.post("/documents", response_model=DocumentOut, status_code=201)
    def create_document(body: DocumentIn, p: authz.Principal = Depends(current_principal), conn=Depends(get_conn)):
        doc_id = repository.create_document(conn, p.user_id, body.title, body.content, body.classification.value)
        return dict(repository.get_document_for_owner(conn, doc_id, p.user_id))

    @application.get("/documents/search", response_model=list[DocumentOut])
    def search_documents(
        q: str = Query(min_length=1, max_length=50, pattern=SEARCH_PATTERN),
        p: authz.Principal = Depends(current_principal),
        conn=Depends(get_conn),
    ):
        return [dict(r) for r in repository.search_documents_for_owner(conn, p.user_id, q)]

    @application.get("/documents/{doc_id}", response_model=DocumentOut)
    def get_document(doc_id: int, p: authz.Principal = Depends(current_principal), conn=Depends(get_conn)):
        row = repository.get_document_for_owner(conn, doc_id, p.user_id)
        trace("authz.decision", action="read_document", user_id=p.user_id, doc_id=doc_id, allowed=row is not None)
        if row is None:
            # 404 tanto si no existe como si es ajeno: no se confirma la existencia del recurso.
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        return dict(row)

    @application.delete("/documents/{doc_id}", status_code=204)
    def delete_document(doc_id: int, p: authz.Principal = Depends(current_principal), conn=Depends(get_conn)):
        owner_id = repository.get_document_owner(conn, doc_id)
        if not authz.can_delete_document(p, owner_id):
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        repository.delete_document(conn, doc_id)

    @application.get("/admin/users", response_model=list[UserOut])
    def admin_users(p: authz.Principal = Depends(current_principal), conn=Depends(get_conn)):
        if not authz.can_list_users(p):
            raise HTTPException(status_code=403, detail="Operación no permitida para su rol")
        return [dict(r) for r in repository.list_users(conn)]

    return application


app = create_app()
