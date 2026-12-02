from pydantic import SecretStr
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    database_path: str = "./data/jarvis.db"
    default_provider: str = "auto"  # auto | openai | ollama
    cloud_only: bool = True
    cloud_fallback_enabled: bool = False
    groq_api_key: SecretStr = SecretStr("")
    gemini_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-120b"
    gemini_model: str = "gemini-3.8-flash"
    local_only: bool = False
    openai_api_key: str = ""
    openai_model: str = "gpt-6.2-astra"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    request_timeout_seconds: float = 90.0

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

@lru_cache
def get_settings() -> Settings:
    return Settings()
