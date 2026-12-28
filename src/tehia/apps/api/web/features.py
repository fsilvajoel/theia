"""O que está ligado nesta instalação, para o portal mostrar só o que funciona."""

from typing import Final

from pydantic import BaseModel

from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.settings import Settings


class ProductFeatures(BaseModel):
    """Contrato de ``GET /api/recursos``. Só booleanos e endereços públicos, nada de segredo."""

    whatsapp_number: str | None = None
    """Só dígitos; ``None`` sem ``NUMERO_TEHIA``."""
    muse_url: str | None = None
    challenges: bool = False
    rooms: bool = False
    retrospective: bool = False
    whatsapp_linking: bool = False
    web_notices: bool = False
    single_game: bool = False
    daily_goal: bool = False
    evening_summary: bool = False
    guilds: bool = False
    cards: bool = False
    nudge: bool = False
    battery: bool = False
    admin: bool = False
    """Desta conta, não da instalação."""


_MUSE_PATH: Final = "/muse/mcp"


def product_features(settings: Settings) -> ProductFeatures:
    """As flags passam por ``ConfiguracaoSettings``: o mesmo critério do motor de conversa."""
    config = ConfiguracaoSettings(settings)

    def on(key: str) -> bool:
        return config.get(key) == "true"

    return ProductFeatures(
        whatsapp_number=config.get("numero_tehia"),
        muse_url=(
            settings.MUSE_URL_BASE.strip().rstrip("/") + _MUSE_PATH if settings.MUSE_ATIVO else None
        ),
        challenges=settings.DESAFIOS_ATIVOS,
        rooms=settings.SALAS_ATIVAS,
        retrospective=settings.RETROSPECTIVA_ATIVA,
        whatsapp_linking=settings.LIGAR_WHATSAPP_ATIVO,
        web_notices=settings.AVISOS_WEB_ATIVOS,
        single_game=settings.JOGO_UNICO_ATIVO,
        daily_goal=on("meta_diaria_ativa"),
        evening_summary=settings.FECHAMENTO_ATIVO,
        guilds=on("guildas_ativas"),
        # O card do dia 7 sai junto do fechamento.
        cards=on("cards_ativos") and settings.FECHAMENTO_ATIVO,
        nudge=on("cutucada_ativa"),
        battery=on("bateria_ativa"),
    )
