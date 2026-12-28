"""Configuração validada da web."""

from dataclasses import dataclass, field

from pydantic import AnyHttpUrl

from tehia.settings import Settings


@dataclass(frozen=True, slots=True)
class WebConfig:
    base_url: str
    """Origem pública do portal, normalizada e sem barra no fim."""
    secret: str = field(repr=False)


def web_config(settings: Settings) -> WebConfig | None:
    """``None`` com ``WEB_ATIVA`` desligada."""
    if not settings.WEB_ATIVA or settings.WEB_SEGREDO is None:
        return None
    return WebConfig(
        base_url=str(AnyHttpUrl(settings.WEB_URL_BASE.strip())).rstrip("/"),
        secret=settings.WEB_SEGREDO.get_secret_value(),
    )
