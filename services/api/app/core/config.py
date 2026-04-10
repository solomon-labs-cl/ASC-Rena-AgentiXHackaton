from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "ASC API"
    app_env: str = "development"
    cors_allow_origins: str = "*"
    database_url: str | None = None
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_user: str = "asc"
    postgres_password: str = "asc"
    postgres_db: str = "asc"
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection_name: str = "asc_knowledge"
    openai_api_key: str = ""
    openai_model_multimodal: str = "gpt-5.2"
    openai_model_triage: str = "gpt-5.2"
    openai_model_embeddings: str = "text-embedding-3-large"
    embeddings_vector_size: int = 256
    knowledge_seed_root: str = "/app/knowledge/seed"
    storage_root: str = "/app/storage"
    max_upload_bytes: int = 10 * 1024 * 1024
    max_description_length: int = 5000
    otlp_endpoint: str = ""
    otlp_insecure: bool = True
    observability_service_name: str = "asc-api"
    observability_input_cost_per_million_usd: float = 1.25
    observability_output_cost_per_million_usd: float = 10.0

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origins(self) -> list[str]:
        if self.cors_allow_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]


settings = Settings()
