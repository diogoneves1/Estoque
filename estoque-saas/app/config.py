"""Configuração central — tudo vem de variáveis de ambiente.

Em desenvolvimento, crie um arquivo .env na raiz (veja .env.example).
Em nuvem (Railway/Render/etc.), configure as variáveis no painel da plataforma.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Banco: PostgreSQL em produção, SQLite como fallback local
    database_url: str = "sqlite:///./estoque_dev.db"

    # Segurança — OBRIGATÓRIO trocar em produção
    secret_key: str = "dev-inseguro-troque-em-producao"
    token_horas: int = 12

    # CORS: domínios do frontend separados por vírgula
    # ex.: "https://app.seudominio.com.br,https://seudominio.com.br"
    cors_origins: str = "*"

    # Ambiente: "dev" cria tabelas automaticamente; "prod" exige migração Alembic
    ambiente: str = "dev"

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
