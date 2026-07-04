# Estoque SaaS — Módulo de Estoque (WMS v1)

API multi-tenant de controle de estoque por posição. FastAPI + SQLAlchemy + PostgreSQL, pronta para nuvem.

## O que já faz

- **Onboarding** de clientes (`POST /onboarding`): cria tenant + admin + armazém em uma chamada
- **Autenticação JWT** com `tenant_id` embutido no token (isolamento total entre clientes, testado)
- **Cadastros**: produtos (com controle opcional de lote/validade), lotes, endereços (rua/prédio/nível/posição)
- **Movimentações**: ENTRADA, SAIDA, TRANSFERENCIA, AJUSTE — validação de saldo, trava de concorrência, histórico imutável
- **Saldo por posição**: `GET /saldos?sku=...` (onde está o produto) e `GET /saldos?rua=...` (o que tem na rua)
- **Migrações Alembic** (banco versionado) e **Docker** (roda igual local e em nuvem)

## Rodar localmente — modo rápido (SQLite)

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload
```

Abra `http://localhost:8000/docs`. Login de teste: `admin@demo.com` / `demo123`.

## Rodar localmente — modo produção (Docker + PostgreSQL)

```bash
docker compose up --build
```

Sobe PostgreSQL + API em `http://localhost:8000`, aplicando as migrações Alembic
automaticamente — exatamente como vai rodar na nuvem.

## Deploy em nuvem (Railway ou Render)

1. Suba o repositório no GitHub (o `.gitignore` já protege `.env` e bancos locais)
2. Na plataforma, crie um serviço apontando para o repo — **o Dockerfile é detectado sozinho**
3. Adicione um **PostgreSQL gerenciado** no mesmo projeto
4. Configure as variáveis de ambiente:

| Variável | Valor |
|---|---|
| `DATABASE_URL` | URL do PostgreSQL (a plataforma fornece) |
| `SECRET_KEY` | gere com `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `AMBIENTE` | `prod` |
| `CORS_ORIGINS` | domínio do frontend (ex.: `https://app.seudominio.com.br`) |

5. Deploy. O container aplica `alembic upgrade head` e sobe a API. Teste em `/health` e `/docs`
6. (Depois) Aponte seu domínio: CNAME `app.seudominio.com.br` → URL da plataforma; HTTPS é automático

## Evoluindo o banco daqui pra frente

Alterou `app/models.py`? Gere e aplique a migração:

```bash
alembic revision --autogenerate -m "descricao da mudanca"
alembic upgrade head          # local; em nuvem o container aplica no deploy
```

## Estrutura

```
app/
├── main.py            # aplicação e rotas
├── config.py          # variáveis de ambiente (pydantic-settings)
├── database.py        # engine e sessão
├── models.py          # tabelas SQLAlchemy
├── schemas.py         # contratos Pydantic
├── deps.py            # JWT, hash de senha, usuário atual
├── routers/
│   ├── auth.py
│   ├── onboarding.py  # criação de novos clientes
│   ├── produtos.py
│   ├── enderecos.py
│   └── movimentacoes.py   # inclui GET /saldos
└── services/
    └── estoque.py     # regra de negócio central (única porta de alteração de saldo)
alembic/               # migrações do banco
Dockerfile             # imagem de produção (migra + sobe API)
docker-compose.yml     # ambiente local com PostgreSQL
```

## Próximos passos sugeridos

- Frontend React mobile-first (operador no corredor) + consulta do gestor
- Leitura de código de barras pela câmera (html5-qrcode)
- Proteger `/onboarding` com chave de cadastro antes de abrir ao público
- Inventário rotativo e relatório de divergências
