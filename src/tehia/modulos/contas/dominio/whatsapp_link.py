"""Prazos, limites e tipos da ligação do WhatsApp. Sem I/O."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final

from tehia.shared.ids import UsuarioId

CODE_TTL: Final = timedelta(minutes=10)
MAX_FAILED_ATTEMPTS: Final = 5
ATTEMPTS_WINDOW: Final = timedelta(minutes=15)
CODE_MESSAGE_PREFIX: Final = "LIGAR "


class LinkState(StrEnum):
    WAITING_CODE = "waiting_code"
    """O código está na tela, ninguém o enviou."""
    WAITING_PHONE = "waiting_phone"
    """Chegou pelo WhatsApp; falta o "sim" de lá."""
    WAITING_WEB = "waiting_web"
    """Falta a confirmação de quem está logado."""


@dataclass(frozen=True, slots=True)
class AccountFacts:
    registered: bool
    """Aceitou o termo (``consentiu_em`` preenchido)."""
    phone_suffix: str | None
    """4 últimos dígitos; ``None`` sem telefone. O número inteiro não sai do repositório."""
    has_web_access: bool
    """Tem e-mail em ``acessos``."""


@dataclass(frozen=True, slots=True)
class PendingLink:
    user_id: UsuarioId
    """A conta da web que pediu o código."""
    state: LinkState
    phone_user_id: UsuarioId | None
    expires_at: datetime


class IssueStatus(StrEnum):
    ISSUED = "issued"
    ALREADY_LINKED = "already_linked"
    ACCOUNT_MISSING = "account_missing"


@dataclass(frozen=True, slots=True)
class IssueResult:
    status: IssueStatus
    code: str | None = field(default=None, repr=False)
    """Em claro, só nesta resposta."""
    expires_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class PendingView:
    state: LinkState
    expires_at: datetime
    phone_suffix: str | None
    """De quem enviou o código; só a partir de ``WAITING_WEB``."""
    merges_accounts: bool
    """O número já tem cadastro: confirmar junta duas contas."""


@dataclass(frozen=True, slots=True)
class LinkView:
    linked: bool
    phone_suffix: str | None
    pending: PendingView | None


class ConfirmStatus(StrEnum):
    LINKED = "linked"
    NOTHING_PENDING = "nothing_pending"
    """Sem código, vencido, ou o WhatsApp ainda não disse "sim"."""
    ALREADY_LINKED = "already_linked"
    CODE_CHANGED = "code_changed"
    """O pendente não é o que a tela mostrou."""


def phone_suffix(phone: str) -> str:
    """4 últimos dígitos do número, sem o sufixo ``@...`` do canal."""
    number = phone.partition("@")[0]
    return "".join(char for char in number if char.isdigit())[-4:]


def has_letter_and_digit(code: str) -> bool:
    """Sem os dois, um código poderia ser uma palavra ou um número digitado à toa."""
    return any(char.isalpha() for char in code) and any(char.isdigit() for char in code)
