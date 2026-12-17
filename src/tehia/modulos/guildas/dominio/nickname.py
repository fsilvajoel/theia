"""Apelido: o único nome que os outros veem no ranking."""

import re
from collections.abc import Callable, Set
from typing import Final

_NICKNAME: Final = re.compile(r"[A-Za-z0-9_]{3,20}")
_MAX_LENGTH: Final = 20

ChooseNumber = Callable[[int], int]


def is_valid_nickname(nickname: str) -> bool:
    """3 a 20 letras, números ou ``_``; só dígitos não vale, pode ser um telefone."""
    return _NICKNAME.fullmatch(nickname) is not None and not nickname.isdigit()


def variations(nickname: str, choose: ChooseNumber) -> list[str]:
    """Candidatos para um apelido ocupado, todos válidos."""
    suffixes = ["_1", "_2", "27", f"_{choose(900) + 100}", f"_{choose(9000) + 1000}"]
    return [nickname[: _MAX_LENGTH - len(suffix)] + suffix for suffix in suffixes]


def first_free(candidates: list[str], taken: Set[str]) -> str | None:
    """``taken`` em minúsculas: o apelido não diferencia maiúsculas."""
    return next((item for item in candidates if item.lower() not in taken), None)
