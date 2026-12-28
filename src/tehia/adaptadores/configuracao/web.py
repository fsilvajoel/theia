"""Configuração validada da web."""

from base64 import b32decode
from dataclasses import dataclass, field
from typing import Final

import structlog
from pydantic import AnyHttpUrl, SecretStr

from tehia.settings import Settings

_log = structlog.get_logger(__name__)
_TOTP_KEY_MIN_BYTES: Final = 16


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


@dataclass(frozen=True, slots=True)
class AdminConfig:
    """Quem administra pelo portal e o segredo do segundo fator."""

    emails: frozenset[str] = field(repr=False)
    """Sem espaços nas pontas e em minúsculas."""
    totp_key: bytes = field(repr=False)


def admin_config(settings: Settings) -> AdminConfig | None:
    """``None`` (área desligada) sem as duas variáveis ou com segredo fraco ou ilegível."""
    listed, secret = settings.ADMIN_WEB_EMAILS, settings.ADMIN_TOTP_SECRET
    if not settings.WEB_ATIVA or listed is None or secret is None:
        return None
    emails = frozenset(
        item.strip().lower() for item in listed.get_secret_value().split(",") if item.strip()
    )
    typed = "".join(secret.get_secret_value().split()).upper().rstrip("=")
    try:
        key = b32decode(typed + "=" * (-len(typed) % 8))
    except ValueError:
        key = b""
    if not emails or len(key) < _TOTP_KEY_MIN_BYTES:
        # Só o nome do problema: o valor nunca vai ao log.
        _log.warning("admin.configuracao_invalida")
        return None
    return AdminConfig(emails, key)


def web_config(settings: Settings) -> WebConfig | None:
    """``None`` com ``WEB_ATIVA`` desligada."""
    if not settings.WEB_ATIVA or settings.WEB_SEGREDO is None:
        return None
    return WebConfig(
        base_url=str(AnyHttpUrl(settings.WEB_URL_BASE.strip())).rstrip("/"),
        secret=settings.WEB_SEGREDO.get_secret_value(),
    )
