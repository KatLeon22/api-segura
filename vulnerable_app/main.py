# ⚠️ VERSIÓN DELIBERADAMENTE VULNERABLE - SOLO LABORATORIO AISLADO (127.0.0.1) ⚠️
import sqlite3

import jwt
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import authz, db, repository
from app.models import DocumentOut, LoginIn, TokenOut
from app.security import create_token, decode_token, verify_password
from vulnerable_app import repository_vuln

bearer = HTTPBearer(auto_error=False)


def create_app(db_path: str = "vulnerable.db") -> FastAPI:
    application = FastAPI(title="⚠️ API VULNERABLE (didáctica) ⚠️", version="1.0.0-vuln")
    conn = db.connect(db_path)
    db.init_db(conn)
    application.state.conn = conn

    def get_conn(request: Request) -> sqlite3.Connection:
        return request.app.state.conn

    def current_principal(creds: HTTPAuthorizationCredentials | None = Depends(bearer), conn=Depends(get_conn)):
        if creds is None:
            raise HTTPException(401, "No autenticado")
        try:
            claims = decode_token(creds.credentials)
        except jwt.PyJWTError:
            raise HTTPException(401, "No autenticado")
        user = repository.get_user_by_id(conn, int(claims["sub"]))
        return authz.Principal(user["id"], user["username"], user["role"])

    @application.post("/auth/login", response_model=TokenOut)
    def login(body: LoginIn, conn=Depends(get_conn)):
        user = repository.get_user_by_username(conn, body.username)
        if user is None or not verify_password(body.password, user["password_hash"]):
            raise HTTPException(401, "Credenciales inválidas")
        return TokenOut(access_token=create_token(user["id"], user["username"], user["role"]))

    @application.get("/documents/search")
    def search(q: str, p=Depends(current_principal), conn=Depends(get_conn)):
        # Sin validación de entrada + SQL concatenado
        try:
            return [dict(r) for r in repository_vuln.search_documents(conn, p.user_id, q)]
        except sqlite3.Error as exc:
            # Además filtra el error de la BD al cliente
            raise HTTPException(500, f"Error SQL: {exc}")

    @application.get("/documents/{doc_id}", response_model=DocumentOut)
    def get_document(doc_id: int, p=Depends(current_principal), conn=Depends(get_conn)):
        row = repository_vuln.get_document_by_id(conn, doc_id)  # sin verificación de propietario
        if row is None:
            raise HTTPException(404, "Documento no encontrado")
        return dict(row)

    return application


app = create_app()
