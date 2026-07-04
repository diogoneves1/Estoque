"""Cria um tenant, um usuário e dados de exemplo para testar a API.

Uso:  python seed.py
Login de teste:  admin@demo.com / demo123
"""
from app.database import SessionLocal, engine
from app.models import Base, Tenant, Usuario, Armazem, Endereco, Produto
from app.deps import hash_senha

Base.metadata.create_all(bind=engine)
db = SessionLocal()

tenant = Tenant(nome="Armazém Demo Ltda", cnpj="00.000.000/0001-00")
db.add(tenant)
db.flush()

db.add(Usuario(
    tenant_id=tenant.id,
    nome="Admin Demo",
    email="admin@demo.com",
    senha_hash=hash_senha("demo123"),
    papel="admin",
))

armazem = Armazem(tenant_id=tenant.id, nome="CD Principal")
db.add(armazem)
db.flush()

for rua in ["A", "B"]:
    for predio in ["01", "02", "03"]:
        for nivel in ["1", "2"]:
            db.add(Endereco(
                tenant_id=tenant.id, armazem_id=armazem.id,
                rua=rua, predio=predio, nivel=nivel, posicao="1",
            ))

db.add(Produto(
    tenant_id=tenant.id, sku="2101", ean="7891000000011",
    descricao="Produto exemplo 2101", unidade="CX",
    controla_lote=True, controla_validade=True,
    fator_caixa=12, fator_pallet=60,
))
db.add(Produto(
    tenant_id=tenant.id, sku="2301",
    descricao="Produto exemplo 2301", unidade="CX",
))

db.commit()
db.close()
print("Seed concluído. Login: admin@demo.com / demo123")
