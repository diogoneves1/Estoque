"""Schemas Pydantic — contratos de entrada e saída da API."""
import uuid
from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field

from app.models import TipoMovimentacao


# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Produto ----------
class ProdutoCreate(BaseModel):
    sku: str = Field(max_length=40)
    ean: str | None = Field(default=None, max_length=14)
    descricao: str = Field(max_length=255)
    unidade: str = "UN"
    controla_lote: bool = False
    controla_validade: bool = False
    fator_caixa: int | None = None
    fator_pallet: int | None = None


class ProdutoOut(ProdutoCreate):
    id: uuid.UUID
    ativo: bool

    model_config = {"from_attributes": True}


# ---------- Endereço ----------
class EnderecoCreate(BaseModel):
    armazem_id: uuid.UUID
    rua: str
    predio: str
    nivel: str
    posicao: str
    tipo: str = "porta-pallet"
    capacidade_pallets: int = 1


class EnderecoOut(EnderecoCreate):
    id: uuid.UUID
    ativo: bool
    codigo: str

    model_config = {"from_attributes": True}


# ---------- Lote ----------
class LoteCreate(BaseModel):
    produto_id: uuid.UUID
    codigo: str
    validade: date | None = None


class LoteOut(LoteCreate):
    id: uuid.UUID

    model_config = {"from_attributes": True}


# ---------- Movimentação ----------
class MovimentacaoCreate(BaseModel):
    tipo: TipoMovimentacao
    produto_id: uuid.UUID
    quantidade: Decimal
    lote_id: uuid.UUID | None = None
    endereco_origem_id: uuid.UUID | None = None
    endereco_destino_id: uuid.UUID | None = None
    documento: str | None = None
    observacao: str | None = None


class MovimentacaoOut(MovimentacaoCreate):
    id: uuid.UUID
    usuario_id: uuid.UUID
    criado_em: datetime

    model_config = {"from_attributes": True}


# ---------- Saldo ----------
class SaldoOut(BaseModel):
    endereco_codigo: str
    produto_sku: str
    produto_descricao: str
    lote_codigo: str | None
    lote_validade: date | None
    quantidade: Decimal
