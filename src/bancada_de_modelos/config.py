"""Configuracoes lidas do ambiente ou do arquivo .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_level: str = "INFO"
    gemini_api_key: str = ""
    ollama_url: str = "http://localhost:11434"
    modelo_padrao: str = "gemini-3.6-flash"
    pausa_gemini_segundos: float = 6.0


settings = Settings()
