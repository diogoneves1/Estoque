from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.models import Base
from app.routers import auth, produtos, enderecos, movimentacoes, onboarding, armazens

app = FastAPI(
    title="Estoque SaaS — Módulo de Estoque (WMS v1)",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(onboarding.router)
app.include_router(armazens.router)
app.include_router(produtos.router)
app.include_router(enderecos.router)
app.include_router(movimentacoes.router)


@app.on_event("startup")
def preparar_banco():
    # Em dev, cria as tabelas direto para agilizar.
    # Em produção, o banco é versionado pelo Alembic (alembic upgrade head).
    if settings.ambiente == "dev":
        Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok", "ambiente": settings.ambiente}
