from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "llmorders"
    app_env: str = "dev"

    duckdb_path: str = "data/orders.duckdb"

    llm_provider: str = "gemini"
    llm_model: str = "gemini-flash-latest"
    llm_temperature: float = 0.0
    llm_timeout_seconds: int = 30

    gemini_api_key: str = ""
    gemini_api_version: str = "v1beta"

    openai_api_key: str = ""
    openai_base_url: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
