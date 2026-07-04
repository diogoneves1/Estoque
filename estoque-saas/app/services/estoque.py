"""Regra de negócio central: registrar movimentações e manter o saldo consistente.

Princípios:
- Toda alteração de saldo passa por registrar_movimentacao() — nunca UPDATE direto.
- Tudo roda dentro de UMA transação: ou grava movimentação + saldo, ou nada.
- SAIDA/TRANSFERENCIA validam saldo disponível antes (sem saldo negativo).
"""
import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Movimentacao, SaldoPosicao, TipoMovimentacao, Produto, Endereco
)


class ErroDeEstoque(Exception):
    """Erro de regra de negócio (vira HTTP 422 na API)."""


def _obter_ou_criar_saldo(
    db: Session,
    tenant_id: uuid.UUID,
    endereco_id: uuid.UUID,
    produto_id: uuid.UUID,
    lote_id: uuid.UUID | None,
) -> SaldoPosicao:
    stmt = select(SaldoPosicao).where(
        SaldoPosicao.tenant_id == tenant_id,
        SaldoPosicao.endereco_id == endereco_id,
        SaldoPosicao.produto_id == produto_id,
        SaldoPosicao.lote_id == lote_id,
    ).with_for_update()  # trava a linha: dois operadores não corrompem o mesmo saldo
    saldo = db.execute(stmt).scalar_one_or_none()
    if saldo is None:
        saldo = SaldoPosicao(
            tenant_id=tenant_id,
            endereco_id=endereco_id,
            produto_id=produto_id,
            lote_id=lote_id,
            quantidade=Decimal("0"),
        )
        db.add(saldo)
        db.flush()
    return saldo


def registrar_movimentacao(
    db: Session,
    *,
    tenant_id: uuid.UUID,
    usuario_id: uuid.UUID,
    tipo: TipoMovimentacao,
    produto_id: uuid.UUID,
    quantidade: Decimal,
    lote_id: uuid.UUID | None = None,
    endereco_origem_id: uuid.UUID | None = None,
    endereco_destino_id: uuid.UUID | None = None,
    documento: str | None = None,
    observacao: str | None = None,
) -> Movimentacao:
    if quantidade <= 0 and tipo != TipoMovimentacao.AJUSTE:
        raise ErroDeEstoque("Quantidade deve ser maior que zero.")

    produto = db.get(Produto, produto_id)
    if produto is None or produto.tenant_id != tenant_id:
        raise ErroDeEstoque("Produto não encontrado.")
    if produto.controla_lote and lote_id is None:
        raise ErroDeEstoque(f"Produto {produto.sku} exige informar o lote.")

    def _validar_endereco(endereco_id: uuid.UUID, papel: str) -> None:
        e = db.get(Endereco, endereco_id)
        if e is None or e.tenant_id != tenant_id:
            raise ErroDeEstoque(f"Endereço de {papel} não encontrado.")
        if not e.ativo:
            raise ErroDeEstoque(f"Endereço {e.codigo} está inativo.")

    if tipo == TipoMovimentacao.ENTRADA:
        if endereco_destino_id is None:
            raise ErroDeEstoque("ENTRADA exige endereço de destino.")
        _validar_endereco(endereco_destino_id, "destino")
        saldo = _obter_ou_criar_saldo(db, tenant_id, endereco_destino_id, produto_id, lote_id)
        saldo.quantidade = Decimal(saldo.quantidade) + quantidade

    elif tipo == TipoMovimentacao.SAIDA:
        if endereco_origem_id is None:
            raise ErroDeEstoque("SAIDA exige endereço de origem.")
        _validar_endereco(endereco_origem_id, "origem")
        saldo = _obter_ou_criar_saldo(db, tenant_id, endereco_origem_id, produto_id, lote_id)
        if Decimal(saldo.quantidade) < quantidade:
            raise ErroDeEstoque(
                f"Saldo insuficiente: disponível {saldo.quantidade}, solicitado {quantidade}."
            )
        saldo.quantidade = Decimal(saldo.quantidade) - quantidade

    elif tipo == TipoMovimentacao.TRANSFERENCIA:
        if endereco_origem_id is None or endereco_destino_id is None:
            raise ErroDeEstoque("TRANSFERENCIA exige origem e destino.")
        if endereco_origem_id == endereco_destino_id:
            raise ErroDeEstoque("Origem e destino não podem ser o mesmo endereço.")
        _validar_endereco(endereco_origem_id, "origem")
        _validar_endereco(endereco_destino_id, "destino")
        saldo_origem = _obter_ou_criar_saldo(db, tenant_id, endereco_origem_id, produto_id, lote_id)
        if Decimal(saldo_origem.quantidade) < quantidade:
            raise ErroDeEstoque(
                f"Saldo insuficiente na origem: disponível {saldo_origem.quantidade}."
            )
        saldo_origem.quantidade = Decimal(saldo_origem.quantidade) - quantidade
        saldo_destino = _obter_ou_criar_saldo(db, tenant_id, endereco_destino_id, produto_id, lote_id)
        saldo_destino.quantidade = Decimal(saldo_destino.quantidade) + quantidade

    elif tipo == TipoMovimentacao.AJUSTE:
        # AJUSTE: quantidade é o DELTA (positivo soma, negativo subtrai).
        if endereco_destino_id is None:
            raise ErroDeEstoque("AJUSTE exige o endereço ajustado (destino).")
        _validar_endereco(endereco_destino_id, "destino")
        saldo = _obter_ou_criar_saldo(db, tenant_id, endereco_destino_id, produto_id, lote_id)
        novo = Decimal(saldo.quantidade) + quantidade
        if novo < 0:
            raise ErroDeEstoque("Ajuste resultaria em saldo negativo.")
        saldo.quantidade = novo

    else:
        raise ErroDeEstoque(f"Tipo de movimentação inválido: {tipo}")

    mov = Movimentacao(
        tenant_id=tenant_id,
        tipo=tipo,
        produto_id=produto_id,
        lote_id=lote_id,
        endereco_origem_id=endereco_origem_id,
        endereco_destino_id=endereco_destino_id,
        quantidade=quantidade,
        documento=documento,
        observacao=observacao,
        usuario_id=usuario_id,
    )
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov
