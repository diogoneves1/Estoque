"""Autenticação JWT + injeção do usuário/tenant em cada request.

O tenant_id NUNCA vem do cliente — vem de dentro do token, gerado no login.
Assim um cliente não consegue consultar dados de outro nem forjando requests.
"""
import uuid
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Usuario

SECRET_KEY = settings.secret_key
ALGORITHM = "HS256"
TOKEN_HORAS = settings.token_horas

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_senha(senha: str) -> str:
    return pwd.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return pwd.verify(senha, senha_hash)


def criar_token(usuario: Usuario) -> str:
    payload = {
        "sub": str(usuario.id),
        "tenant_id": str(usuario.tenant_id),
        "papel": usuario.papel,
        "exp": datetime.utcnow() + timedelta(hours=TOKEN_HORAS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def usuario_atual(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> Usuario:
    erro = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciais inválidas")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        usuario_id = uuid.UUID(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise erro
    usuario = db.get(Usuario, usuario_id)
    if usuario is None or not usuario.ativo:
        raise erro
    return usuario
