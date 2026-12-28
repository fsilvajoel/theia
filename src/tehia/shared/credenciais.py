"""Segredos opacos, resumos e códigos curtos, comuns ao Muse, à conta web e aos desafios."""

import hmac
import secrets
from collections.abc import Callable
from hashlib import sha256
from typing import Final

# Sem 0/O, 1/I/L: a pessoa lê numa tela e digita em outra.
LINK_CODE_ALPHABET: Final = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
LINK_CODE_LENGTH: Final = 8

_TOKEN_BYTES: Final = 32

ChooseChar = Callable[[str], str]


def generate_link_code(choose: ChooseChar = secrets.choice) -> str:
    return "".join(choose(LINK_CODE_ALPHABET) for _ in range(LINK_CODE_LENGTH))


def generate_secret_token() -> str:
    """Token opaco, seguro para URL."""
    return secrets.token_urlsafe(_TOKEN_BYTES)


def digest(secret: str, value: str) -> str:
    """HMAC-SHA256 em hexadecimal: a única forma em que credenciais são guardadas."""
    return hmac.new(secret.encode(), value.encode(), sha256).hexdigest()
