"""Modelos do banco de dados — módulo de estoque.

Regras estruturais:
- tenant_id em todas as tabelas de negócio (isolamento multi-cliente).
- SALDO_POSICAO: unicidade por (endereco, produto, lote) — a "foto" atual do estoque.
- MOVIMENTACAO: append-only — nunca editar/apagar; correção = novo AJUSTE.
"""
import uuid
import enum
from datetime import datetime, date

from sqlalchemy import (
    String, Boolean, Integer, Numeric, Date, DateTime,
    ForeignKey, UniqueConstraint, Enum, Index
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID


def novo_id() -> uuid.UUID:
    return uuid.uuid4()


class Base(DeclarativeBase):
    pass


class TipoMovimentacao(str, enum.Enum):
    ENTRADA = "ENTRADA"
    SAIDA = "SAIDA"
    TRANSFERENCIA = "TRANSFERENCIA"
    AJUSTE = "AJUSTE"


class Tenant(Base):
    __tablename__ = "tenant"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    cnpj: Mapped[str | None] = mapped_column(String(18))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    papel: Mapped[str] = mapped_column(String(20), default="operador")  # operador | gestor | admin
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)


class Armazem(Base):
    __tablename__ = "armazem"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)

    enderecos: Mapped[list["Endereco"]] = relationship(back_populates="armazem")


class Endereco(Base):
    __tablename__ = "endereco"
    __table_args__ = (
        UniqueConstraint("armazem_id", "rua", "predio", "nivel", "posicao", name="uq_endereco_coordenada"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    armazem_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("armazem.id"), nullable=False)
    rua: Mapped[str] = mapped_column(String(10), nullable=False)
    predio: Mapped[str] = mapped_column(String(10), nullable=False)
    nivel: Mapped[str] = mapped_column(String(10), nullable=False)
    posicao: Mapped[str] = mapped_column(String(10), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), default="porta-pallet")  # porta-pallet | blocado | picking
    capacidade_pallets: Mapped[int] = mapped_column(Integer, default=1)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)

    armazem: Mapped["Armazem"] = relationship(back_populates="enderecos")

    @property
    def codigo(self) -> str:
        return f"{self.rua}-{self.predio}-{self.nivel}-{self.posicao}"


class Produto(Base):
    __tablename__ = "produto"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sku", name="uq_produto_sku"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(40), nullable=False)
    ean: Mapped[str | None] = mapped_column(String(14), index=True)
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)
    unidade: Mapped[str] = mapped_column(String(10), default="UN")  # UN | CX | KG | L
    controla_lote: Mapped[bool] = mapped_column(Boolean, default=False)
    controla_validade: Mapped[bool] = mapped_column(Boolean, default=False)
    fator_caixa: Mapped[int | None] = mapped_column(Integer)   # unidades por caixa
    fator_pallet: Mapped[int | None] = mapped_column(Integer)  # caixas por pallet
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)


class Lote(Base):
    __tablename__ = "lote"
    __table_args__ = (
        UniqueConstraint("produto_id", "codigo", name="uq_lote_codigo"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    produto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("produto.id"), nullable=False)
    codigo: Mapped[str] = mapped_column(String(40), nullable=False)
    validade: Mapped[date | None] = mapped_column(Date)


class SaldoPosicao(Base):
    __tablename__ = "saldo_posicao"
    __table_args__ = (
        UniqueConstraint("endereco_id", "produto_id", "lote_id", name="uq_saldo_endereco_produto_lote"),
        Index("ix_saldo_tenant_produto", "tenant_id", "produto_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    endereco_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("endereco.id"), nullable=False)
    produto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("produto.id"), nullable=False)
    lote_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("lote.id"), nullable=True)
    quantidade: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False, default=0)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    endereco: Mapped["Endereco"] = relationship()
    produto: Mapped["Produto"] = relationship()
    lote: Mapped["Lote | None"] = relationship()


class Movimentacao(Base):
    """Histórico imutável. Todo evento que altera saldo nasce aqui."""
    __tablename__ = "movimentacao"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=novo_id)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), nullable=False, index=True)
    tipo: Mapped[TipoMovimentacao] = mapped_column(Enum(TipoMovimentacao), nullable=False)
    produto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("produto.id"), nullable=False)
    lote_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("lote.id"))
    endereco_origem_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("endereco.id"))
    endereco_destino_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("endereco.id"))
    quantidade: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)
    documento: Mapped[str | None] = mapped_column(String(60))  # NF, ordem, etc.
    observacao: Mapped[str | None] = mapped_column(String(255))
    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuario.id"), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
