from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "llmorders"
    app_env: str = "dev"

    database_url_writer: str = "postgresql+psycopg://orders_writer:orders_writer@localhost:5432/llmorders"
    database_url_reader: str = "postgresql+psycopg://orders_reader:orders_reader@localhost:5432/llmorders"

    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.0
    llm_timeout_seconds: int = 30

    openai_api_key: str = ""
    openai_base_url: str = ""

    ollama_base_url: str = "http://localhost:11434"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
