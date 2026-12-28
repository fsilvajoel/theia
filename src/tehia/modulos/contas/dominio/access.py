"""Normalizar e-mail, prazos e destino após entrar. Sem I/O."""

import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Final
from zoneinfo import available_timezones

from tehia.shared.ids import UsuarioId

LOGIN_LINK_TTL: Final = timedelta(minutes=15)
RESEND_INTERVAL: Final = timedelta(seconds=60)
SESSION_TTL: Final = timedelta(days=30)
MAX_TIMEZONE_LENGTH: Final = 64

_EMAIL_MAX_LENGTH: Final = 254
# Separadores de cabeçalho: ``a,b@x.com`` endereçaria duas caixas.
_EMAIL_FORBIDDEN: Final = frozenset(',;:<>()[]\\"')
_NEXT_PATH: Final = re.compile(
    r"/|/espaco|/conta|/jogo|/ajuda|/desafios/novo"
    r"|/desafios/[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}(?:/sala)?"
    r"|/convite/[A-Za-z0-9_-]{22,64}"
)


@dataclass(frozen=True, slots=True)
class WebSession:
    user_id: UsuarioId
    timezone: str
    registered: bool
    """Aceitou o termo (``consentiu_em`` preenchido)."""


def normalize_email(typed: str) -> str | None:
    """Sem espaços nas pontas e em minúsculas; ``None`` se inválido.

    Até 254 caracteres, uma ``@``, domínio com ponto, sem espaço nem caractere de controle.
    """
    email = typed.strip().lower()
    if len(email) > _EMAIL_MAX_LENGTH or any(
        char.isspace() or not char.isprintable() or char in _EMAIL_FORBIDDEN for char in email
    ):
        return None
    local, separator, domain = email.partition("@")
    if not local or not separator or "@" in domain:
        return None
    labels = domain.split(".")
    if len(labels) < 2 or not all(labels):
        return None
    return email


def safe_next_path(path: str | None) -> str:
    """Destino interno permitido após entrar; qualquer outro vira ``/``.

    Aceitos: ``/``, ``/espaco``, ``/conta``, ``/jogo``, ``/ajuda``, ``/desafios/novo``,
    ``/desafios/<uuid>`` (com ou sem ``/sala``) e ``/convite/<22 a 64 de base64 url>``.
    """
    if path is None or _NEXT_PATH.fullmatch(path) is None:
        return "/"
    return path


def known_timezone(name: str | None) -> str | None:
    """O nome IANA, se o ``zoneinfo`` o conhece; ``None`` para qualquer outro."""
    if name is None or len(name) > MAX_TIMEZONE_LENGTH:
        return None
    # ``localtime`` é o fuso do servidor e ``Factory`` marca "sem fuso".
    if name in ("localtime", "Factory") or name not in available_timezones():
        return None
    return name
