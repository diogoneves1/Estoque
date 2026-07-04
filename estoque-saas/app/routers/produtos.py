import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import usuario_atual
from app.models import Usuario, Produto, Lote
from app.schemas import ProdutoCreate, ProdutoOut, LoteCreate, LoteOut

router = APIRouter(prefix="/produtos", tags=["produtos"])


@router.post("", response_model=ProdutoOut, status_code=201)
def criar_produto(
    dados: ProdutoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    existe = db.execute(
        select(Produto).where(Produto.tenant_id == usuario.tenant_id, Produto.sku == dados.sku)
    ).scalar_one_or_none()
    if existe:
        raise HTTPException(status_code=409, detail=f"SKU {dados.sku} já cadastrado")
    produto = Produto(tenant_id=usuario.tenant_id, **dados.model_dump())
    db.add(produto)
    db.commit()
    db.refresh(produto)
    return produto


@router.get("", response_model=list[ProdutoOut])
def listar_produtos(
    busca: str | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    stmt = select(Produto).where(Produto.tenant_id == usuario.tenant_id, Produto.ativo)
    if busca:
        like = f"%{busca}%"
        stmt = stmt.where(
            Produto.sku.ilike(like) | Produto.descricao.ilike(like) | Produto.ean.ilike(like)
        )
    return db.execute(stmt.order_by(Produto.sku)).scalars().all()


@router.post("/lotes", response_model=LoteOut, status_code=201)
def criar_lote(
    dados: LoteCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    produto = db.get(Produto, dados.produto_id)
    if produto is None or produto.tenant_id != usuario.tenant_id:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    lote = Lote(tenant_id=usuario.tenant_id, **dados.model_dump())
    db.add(lote)
    db.commit()
    db.refresh(lote)
    return lote
