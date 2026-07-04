from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import usuario_atual
from app.models import Usuario, Armazem

router = APIRouter(prefix="/armazens", tags=["armazens"])


class ArmazemCreate(BaseModel):
    nome: str = Field(max_length=120)


class ArmazemOut(ArmazemCreate):
    id: str

    model_config = {"from_attributes": False}


@router.get("", response_model=list[ArmazemOut])
def listar_armazens(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    armazens = db.execute(
        select(Armazem).where(Armazem.tenant_id == usuario.tenant_id).order_by(Armazem.nome)
    ).scalars().all()
    return [ArmazemOut(id=str(a.id), nome=a.nome) for a in armazens]


@router.post("", response_model=ArmazemOut, status_code=201)
def criar_armazem(dados: ArmazemCreate, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    a = Armazem(tenant_id=usuario.tenant_id, nome=dados.nome)
    db.add(a)
    db.commit()
    db.refresh(a)
    return ArmazemOut(id=str(a.id), nome=a.nome)
