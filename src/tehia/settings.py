from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # o Coolify cria variáveis vazias
        extra="ignore",
    )

    DATABASE_URL: str
    EVOLUTION_API_KEY: SecretStr
    EVOLUTION_URL: str = "http://evolution:8080"
    EVOLUTION_INSTANCE: str = "tehia"
    EVOLUTION_AUDIO_MAX_BYTES: int = Field(default=16 * 1024 * 1024, gt=0)
    WEBHOOK_APIKEY: SecretStr
    CHAVE_MESTRA: SecretStr
    ECO_DESTINO_TESTE: str = ""
    HEARTBEAT_URL: str | None = None
    OPENROUTER_API_KEY: SecretStr | None = None
    GROQ_API_KEY: SecretStr | None = None
    # Token Bearer da API administrativa (/admin/*). Ausente: as rotas nem são montadas.
    ADMIN_API_TOKEN: SecretStr | None = None
    ECO_ATIVO: bool = False
    ENQUETE_ATIVA: bool = False
    ROTEAMENTO_IA_ATIVO: bool = False
    BATERIA_ATIVA: bool = False
    BATERIA_ENCERRAMENTO: str = ""
    FECHAMENTO_ATIVO: bool = False
    NUMERO_OPERADOR: str = ""
    CUTUCADA_ATIVA: bool = False
    CARDS_ATIVOS: bool = False
    NUMERO_TEHIA: str = ""
    GUILDAS_ATIVAS: bool = False
    GUILDAS_BLOQUEIO_DIA8: bool = True
    URL_PUBLICA: str = ""
    CAPTURA_IA_LIMITE_DIARIO: int = 20
    LEMBRETE_INTERVALO_REDUZIDO_MINUTOS: int | None = Field(default=None, ge=31)
    LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS: int | None = Field(default=None, ge=1, le=120)
    DEMO_ATIVA: bool = False
    # Expõe /docs, /redoc e /openapi.json. Desligado por padrão: ligar só em desenvolvimento.
    DOCS_ATIVOS: bool = False
    ESPACAMENTO_ENVIOS_SEGUNDOS: float = Field(default=2.0)
