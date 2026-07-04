"""Onboarding: cria um novo cliente (tenant) com seu primeiro usuário admin
e um armazém inicial — tudo em uma chamada.

Protegido por uma chave de cadastro (SIGNUP_KEY futura) ou, por ora, uso interno:
você mesmo cadastra os clientes do piloto. Quando abrir cadastro público,
adicione verificação de e-mail e captcha.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import hash_senha
from app.models import Tenant, Usuario, Armazem

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


class OnboardingRequest(BaseModel):
    empresa_nome: str = Field(max_length=120)
    empresa_cnpj: str | None = Field(default=None, max_length=18)
    armazem_nome: str = "Armazém Principal"
    admin_nome: str = Field(max_length=120)
    admin_email: EmailStr
    admin_senha: str = Field(min_length=8)


class OnboardingResponse(BaseModel):
    tenant_id: str
    armazem_id: str
    mensagem: str


@router.post("", response_model=OnboardingResponse, status_code=201)
def criar_cliente(dados: OnboardingRequest, db: Session = Depends(get_db)):
    email_existe = db.execute(
        select(Usuario).where(Usuario.email == dados.admin_email)
    ).scalar_one_or_none()
    if email_existe:
        raise HTTPException(status_code=409, detail="E-mail já cadastrado")

    tenant = Tenant(nome=dados.empresa_nome, cnpj=dados.empresa_cnpj)
    db.add(tenant)
    db.flush()

    db.add(Usuario(
        tenant_id=tenant.id,
        nome=dados.admin_nome,
        email=dados.admin_email,
        senha_hash=hash_senha(dados.admin_senha),
        papel="admin",
    ))

    armazem = Armazem(tenant_id=tenant.id, nome=dados.armazem_nome)
    db.add(armazem)
    db.commit()

    return OnboardingResponse(
        tenant_id=str(tenant.id),
        armazem_id=str(armazem.id),
        mensagem=f"Cliente {dados.empresa_nome} criado. Faça login em /auth/login.",
    )
