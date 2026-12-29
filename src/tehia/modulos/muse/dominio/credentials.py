"""Código de vínculo, tokens opacos e prazos do conector do Muse. Sem I/O."""

from datetime import timedelta
from typing import Final

from tehia.shared.credenciais import LINK_CODE_ALPHABET as LINK_CODE_ALPHABET
from tehia.shared.credenciais import LINK_CODE_LENGTH as LINK_CODE_LENGTH
from tehia.shared.credenciais import digest as digest
from tehia.shared.credenciais import generate_link_code as generate_link_code
from tehia.shared.credenciais import generate_secret_token as generate_secret_token

SCOPE_READ: Final = "gamification:read"
SCOPE_WRITE: Final = "gamification:write"
ALL_SCOPES: Final = (SCOPE_READ, SCOPE_WRITE)

LINK_CODE_TTL: Final = timedelta(minutes=10)
AUTHORIZATION_TTL: Final = timedelta(minutes=15)
MAX_LINK_CODE_ATTEMPTS: Final = 5
AUTHORIZATION_CODE_TTL: Final = timedelta(minutes=5)
ACCESS_TOKEN_TTL: Final = timedelta(hours=1)
REFRESH_TOKEN_TTL: Final = timedelta(days=30)

# Muda quando o texto do aceite mudar; fica gravada no vínculo. Cada versão nova entra nos
# conjuntos abaixo conforme o que o texto dela cita: é isso que libera as ferramentas.
CONSENT_VERSION: Final = "2026-12-29-tarefas"
# Texto que também cita os desafios; só com ``DESAFIOS_ATIVOS``.
CONSENT_VERSION_CHALLENGES: Final = "2026-12-29-tarefas-desafios"

_WITH_CHALLENGES: Final = frozenset(
    {"2026-12-28", "2026-12-29-desafios", CONSENT_VERSION_CHALLENGES}
)
# Só estes textos falam em remover, remarcar e desfazer.
_WITH_TASK_CHANGES: Final = frozenset({CONSENT_VERSION, CONSENT_VERSION_CHALLENGES})
# Aceites antigos não falam em criar tarefas.
_WITH_TASK_CREATION: Final = _WITH_TASK_CHANGES | {"2026-12-29", "2026-12-29-desafios"}


def covers_challenges(consent_version: str) -> bool:
    """O aceite gravado cita os desafios?"""
    return consent_version in _WITH_CHALLENGES


def covers_task_creation(consent_version: str) -> bool:
    """O aceite gravado diz que o Muse cria tarefas?"""
    return consent_version in _WITH_TASK_CREATION


def covers_task_changes(consent_version: str) -> bool:
    """O aceite gravado diz que o Muse remove, remarca e desfaz?"""
    return consent_version in _WITH_TASK_CHANGES


def normalize_link_code(typed: str) -> str | None:
    """Aceita minúsculas, espaços e hífens; ``None`` se não tem a forma de um código."""
    code = "".join(char for char in typed.upper() if char not in " -")
    if len(code) != LINK_CODE_LENGTH or any(char not in LINK_CODE_ALPHABET for char in code):
        return None
    return code
