"""Configuração validada da web."""

from dataclasses import dataclass, field

from tehia.settings import Settings


@dataclass(frozen=True, slots=True)
class WebConfig:
    base_url: str
    secret: str = field(repr=False)


def web_config(settings: Settings) -> WebConfig | None:
    """``None`` com ``WEB_ATIVA`` desligada."""
    raise NotImplementedError
