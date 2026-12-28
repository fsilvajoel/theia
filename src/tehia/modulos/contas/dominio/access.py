"""Normalizar e-mail, prazos e destino após entrar. Sem I/O."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Final

from tehia.shared.ids import UsuarioId

LOGIN_LINK_TTL: Final = timedelta(minutes=15)
RESEND_INTERVAL: Final = timedelta(seconds=60)
SESSION_TTL: Final = timedelta(days=30)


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
    raise NotImplementedError


def safe_next_path(path: str | None) -> str:
    """Destino interno permitido após entrar; qualquer outro vira ``/``.

    Aceitos: ``/``, ``/espaco``, ``/conta``, ``/desafios/novo``, ``/desafios/<uuid>`` e
    ``/convite/<22 a 64 caracteres de base64 url>``.
    """
    raise NotImplementedError
