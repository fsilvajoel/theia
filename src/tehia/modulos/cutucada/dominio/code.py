"""Código de convite: base32 sem os caracteres que se confundem (0, O, 1, I)."""

import secrets
from collections.abc import Callable
from typing import Final

CODE_ALPHABET: Final = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LENGTH: Final = 6

ChooseChar = Callable[[str], str]


def generate_code(choose: ChooseChar = secrets.choice) -> str:
    return "".join(choose(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def is_valid_code(code: str) -> bool:
    return len(code) == CODE_LENGTH and all(char in CODE_ALPHABET for char in code)
