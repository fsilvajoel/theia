"""Configuração validada da web."""

from dataclasses import dataclass, field

from pydantic import AnyHttpUrl, SecretStr

from tehia.settings import Settings


@dataclass(frozen=True, slots=True)
class WebConfig:
    base_url: str
    """Origem pública do portal, normalizada e sem barra no fim."""
    secret: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class FixedLogin:
    """A única conta que entra por senha."""

    email: str = field(repr=False)
    """Sem espaços nas pontas e em minúsculas."""
    password: SecretStr


def fixed_login(settings: Settings) -> FixedLogin | None:
    """``None`` sem as duas variáveis."""
    email, password = settings.LOGIN_FIXO_EMAIL, settings.LOGIN_FIXO_SENHA
    if not settings.fixed_login_active or email is None or password is None:
        return None
    return FixedLogin(email.get_secret_value().strip().lower(), password)


def web_config(settings: Settings) -> WebConfig | None:
    """``None`` com ``WEB_ATIVA`` desligada."""
    if not settings.WEB_ATIVA or settings.WEB_SEGREDO is None:
        return None
    return WebConfig(
        base_url=str(AnyHttpUrl(settings.WEB_URL_BASE.strip())).rstrip("/"),
        secret=settings.WEB_SEGREDO.get_secret_value(),
    )
