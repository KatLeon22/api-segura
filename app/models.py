"""Esquemas de entrada/salida con validación positiva (ASVS 2.2.1).
extra='forbid' rechaza campos no declarados (p. ej. owner_id) -> evita asignación masiva."""
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

SEARCH_PATTERN = r"^[\w\sáéíóúÁÉÍÓÚñÑ\-\.]{1,50}$"


class Classification(str, Enum):
    publico = "publico"
    interno = "interno"
    confidencial = "confidencial"


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class DocumentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=5000)
    classification: Classification


class DocumentOut(BaseModel):
    id: int
    owner_id: int
    title: str
    content: str
    classification: Classification


class UserOut(BaseModel):
    id: int
    username: str
    role: str
