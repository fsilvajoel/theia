"""Reconhece os comandos de guilda. Só vale a mensagem inteira."""

import re
from dataclasses import dataclass
from typing import Final, Literal

GuildAction = Literal["create", "join", "leave", "ranking", "invite"]

# Código de guilda: 8 caracteres sem 0, O, 1, I, sempre com algum dígito. O tamanho o separa
# do código de convite (6) e o dígito evita confundir com palavra ("entrar academia").
GUILD_CODE_ALPHABET: Final = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
GUILD_CODE_LENGTH: Final = 8
_CODE: Final = rf"(?=[a-hj-np-z]*[2-9])[a-hj-np-z2-9]{{{GUILD_CODE_LENGTH}}}"

_PATTERNS: Final[tuple[tuple[GuildAction, re.Pattern[str]], ...]] = (
    ("create", re.compile(r"criar\s+guilda(?:\s+(?P<arg>.*?))?[.!\s]*", re.IGNORECASE)),
    ("join", re.compile(rf"entrar\s+(?P<arg>{_CODE})[.!\s]*", re.IGNORECASE)),
    ("leave", re.compile(rf"sair(?:\s+da\s+guilda)?(?:\s+(?P<arg>{_CODE}))?[.!\s]*", re.I)),
    (
        "invite",
        re.compile(
            rf"(?:cutucar|convidar)(?:\s+(?:para|pra))?(?:\s+a)?\s+guilda(?:\s+(?P<arg>{_CODE}))?[.!\s]*",
            re.IGNORECASE,
        ),
    ),
    ("ranking", re.compile(r"(?:ver\s+)?ranking(?P<arg>)[.!?\s]*", re.IGNORECASE)),
)


@dataclass(frozen=True, slots=True)
class GuildCommand:
    action: GuildAction
    argument: str  # nome (create) ou código em maiúsculas (join, leave, invite); pode ser vazio


def parse_guild_command(text: str) -> GuildCommand | None:
    stripped = text.strip()
    for action, pattern in _PATTERNS:
        found = pattern.fullmatch(stripped)
        if found is None:
            continue
        argument = (found.group("arg") or "").strip()
        if action != "create":
            argument = argument.upper()
        return GuildCommand(action, argument)
    return None
