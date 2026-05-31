from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    anthropic_api_key: str = ""
    anthropic_model_sonnet: str = "claude-sonnet-4-5"
    anthropic_model_haiku: str = "claude-haiku-4-5-20251001"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/amanah_tazkiyah"

    @property
    def sqlalchemy_url(self) -> str:
        # Hosted Postgres providers (Railway, Supabase, Heroku) emit
        # plain `postgresql://`. SQLAlchemy's async stack requires the
        # `+asyncpg` driver suffix — normalize once here.
        url = self.database_url
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    voyage_api_key: str = ""
    embedding_model: str = "voyage-3"
    embedding_dims: int = 1024

    engine_version: str = "0.3.1"
    auto_action_min_confidence: float = 0.90
    auto_send_recall_minutes: int = 30
    max_auto_sends_per_organizer_per_day: int = 1

    log_token_costs: bool = True

    # Comma-separated list of origins allowed by CORS. In demo deploys
    # this is the Vercel URL plus localhost for dev.
    cors_origins: str = "http://localhost:3000"


settings = Settings()
