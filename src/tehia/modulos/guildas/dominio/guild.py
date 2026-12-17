"""Guilda: nome, código de entrada, token da página e linha do ranking."""

import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Final
from uuid import UUID

from tehia.shared.conversa.guilds import GUILD_CODE_ALPHABET, GUILD_CODE_LENGTH

MAX_MEMBERS: Final = 30
MAX_GUILDS_PER_USER: Final = 3
RANKING_DAYS: Final = 7
_TOKEN_BYTES: Final = 16  # 22 caracteres

_NAME: Final = re.compile(r"[\w \-'.!]{3,40}")
# 8 ou mais dígitos, mesmo separados, parecem telefone; o nome aparece na página.
_PHONE_LIKE: Final = re.compile(r"(?:\d[ \-.']*){8,}")

ChooseChar = Callable[[str], str]


@dataclass(frozen=True, slots=True)
class Guild:
    id: UUID
    name: str
    code: str
    token: str


@dataclass(frozen=True, slots=True)
class RankingEntry:
    """Só o que os outros podem ver, mais a soma das razões diárias (cada uma até 1)."""

    nickname: str
    days_on_goal: int
    ratio_sum: float

    @property
    def percent(self) -> int:
        return round(self.ratio_sum / RANKING_DAYS * 100)


def clean_guild_name(name: str) -> str | None:
    cleaned = " ".join(name.split())
    if _NAME.fullmatch(cleaned) is None or _PHONE_LIKE.search(cleaned):
        return None
    return cleaned


def generate_guild_code(choose: ChooseChar = secrets.choice) -> str:
    """Sempre com algum dígito, como o comando ENTRAR espera."""
    while True:
        code = "".join(choose(GUILD_CODE_ALPHABET) for _ in range(GUILD_CODE_LENGTH))
        if any(char.isdigit() for char in code):
            return code


def generate_token() -> str:
    return secrets.token_urlsafe(_TOKEN_BYTES)


def ranking_window(today: str) -> tuple[str, str]:
    """Primeiro e último dia local (AAAA-MM-DD) dos últimos 7 dias, contando hoje."""
    since = date.fromisoformat(today) - timedelta(days=RANKING_DAYS - 1)
    return since.isoformat(), today
