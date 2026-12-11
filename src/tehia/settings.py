from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str
    EVOLUTION_API_KEY: SecretStr
    WEBHOOK_APIKEY: SecretStr
    CHAVE_MESTRA: SecretStr
    HEARTBEAT_URL: str | None = None
    OPENROUTER_API_KEY: SecretStr | None = None
    GROQ_API_KEY: SecretStr | None = None
    ECO_ATIVO: bool = False
