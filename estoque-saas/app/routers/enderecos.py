from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import usuario_atual
from app.models import Usuario, Endereco, Armazem
from app.schemas import EnderecoCreate, EnderecoOut

router = APIRouter(prefix="/enderecos", tags=["enderecos"])


@router.post("", response_model=EnderecoOut, status_code=201)
def criar_endereco(
    dados: EnderecoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    armazem = db.get(Armazem, dados.armazem_id)
    if armazem is None or armazem.tenant_id != usuario.tenant_id:
        raise HTTPException(status_code=404, detail="Armazém não encontrado")
    endereco = Endereco(tenant_id=usuario.tenant_id, **dados.model_dump())
    db.add(endereco)
    db.commit()
    db.refresh(endereco)
    return endereco


@router.get("", response_model=list[EnderecoOut])
def listar_enderecos(
    rua: str | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    stmt = select(Endereco).where(Endereco.tenant_id == usuario.tenant_id, Endereco.ativo)
    if rua:
        stmt = stmt.where(Endereco.rua == rua)
    return db.execute(
        stmt.order_by(Endereco.rua, Endereco.predio, Endereco.nivel, Endereco.posicao)
    ).scalars().all()
