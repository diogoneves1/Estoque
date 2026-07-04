from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import usuario_atual
from app.models import Usuario, Movimentacao, SaldoPosicao, Produto, Endereco, Lote
from app.schemas import MovimentacaoCreate, MovimentacaoOut, SaldoOut
from app.services.estoque import registrar_movimentacao, ErroDeEstoque

router = APIRouter(tags=["estoque"])


@router.post("/movimentacoes", response_model=MovimentacaoOut, status_code=201)
def criar_movimentacao(
    dados: MovimentacaoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    try:
        return registrar_movimentacao(
            db,
            tenant_id=usuario.tenant_id,
            usuario_id=usuario.id,
            **dados.model_dump(),
        )
    except ErroDeEstoque as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/movimentacoes", response_model=list[MovimentacaoOut])
def listar_movimentacoes(
    limite: int = 100,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    stmt = (
        select(Movimentacao)
        .where(Movimentacao.tenant_id == usuario.tenant_id)
        .order_by(Movimentacao.criado_em.desc())
        .limit(min(limite, 500))
    )
    return db.execute(stmt).scalars().all()


@router.get("/saldos", response_model=list[SaldoOut])
def consultar_saldos(
    sku: str | None = None,
    rua: str | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    """Responde às duas perguntas centrais do armazém:
    'onde está o produto X?' (filtro sku) e 'o que tem na rua A?' (filtro rua)."""
    stmt = (
        select(SaldoPosicao, Endereco, Produto, Lote)
        .join(Endereco, SaldoPosicao.endereco_id == Endereco.id)
        .join(Produto, SaldoPosicao.produto_id == Produto.id)
        .outerjoin(Lote, SaldoPosicao.lote_id == Lote.id)
        .where(SaldoPosicao.tenant_id == usuario.tenant_id, SaldoPosicao.quantidade > 0)
    )
    if sku:
        stmt = stmt.where(Produto.sku == sku)
    if rua:
        stmt = stmt.where(Endereco.rua == rua)
    stmt = stmt.order_by(Endereco.rua, Endereco.predio, Endereco.nivel, Endereco.posicao)

    return [
        SaldoOut(
            endereco_codigo=e.codigo,
            produto_sku=p.sku,
            produto_descricao=p.descricao,
            lote_codigo=l.codigo if l else None,
            lote_validade=l.validade if l else None,
            quantidade=s.quantidade,
        )
        for s, e, p, l in db.execute(stmt).all()
    ]
