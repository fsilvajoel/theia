"""Código de vínculo, tokens opacos e prazos do conector do Muse. Sem I/O."""

import hmac
import secrets
from collections.abc import Callable
from datetime import timedelta
from hashlib import sha256
from typing import Final

SCOPE_READ: Final = "gamification:read"
SCOPE_WRITE: Final = "gamification:write"
ALL_SCOPES: Final = (SCOPE_READ, SCOPE_WRITE)

# Sem 0/O, 1/I/L: a pessoa lê no WhatsApp e digita na página.
LINK_CODE_ALPHABET: Final = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
LINK_CODE_LENGTH: Final = 8
LINK_CODE_TTL: Final = timedelta(minutes=10)
AUTHORIZATION_TTL: Final = timedelta(minutes=15)
MAX_LINK_CODE_ATTEMPTS: Final = 5
AUTHORIZATION_CODE_TTL: Final = timedelta(minutes=5)
ACCESS_TOKEN_TTL: Final = timedelta(hours=1)
REFRESH_TOKEN_TTL: Final = timedelta(days=30)

# Muda quando o texto do aceite mudar; fica gravada no vínculo.
CONSENT_VERSION: Final = "2026-12-27"

_TOKEN_BYTES: Final = 32

ChooseChar = Callable[[str], str]


def generate_link_code(choose: ChooseChar = secrets.choice) -> str:
    return "".join(choose(LINK_CODE_ALPHABET) for _ in range(LINK_CODE_LENGTH))


def normalize_link_code(typed: str) -> str | None:
    """Aceita minúsculas, espaços e hífens; ``None`` se não tem a forma de um código."""
    code = "".join(char for char in typed.upper() if char not in " -")
    if len(code) != LINK_CODE_LENGTH or any(char not in LINK_CODE_ALPHABET for char in code):
        return None
    return code


def generate_secret_token() -> str:
    """Token opaco (acesso, renovação, código e pedido de autorização)."""
    return secrets.token_urlsafe(_TOKEN_BYTES)


def digest(secret: str, value: str) -> str:
    """HMAC-SHA256 em hexadecimal: a única forma em que credenciais são guardadas."""
    return hmac.new(secret.encode(), value.encode(), sha256).hexdigest()
