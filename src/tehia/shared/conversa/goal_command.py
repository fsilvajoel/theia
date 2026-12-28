"""Reconhece ``META 5`` e ``SEM META``. Só vale a mensagem inteira."""

import re
from dataclasses import dataclass
from typing import Final

_SET: Final = re.compile(
    r"\s*meta\s+(?:de\s+)?(?P<goal>\d{1,6})(?:\s*(?:pontos?|pts?))?[.!\s]*", re.IGNORECASE
)
_REMOVE: Final = re.compile(r"\s*(?:sem\s+meta|meta\s+sem|tirar\s+(?:a\s+)?meta)[.!\s]*", re.I)


@dataclass(frozen=True, slots=True)
class GoalCommand:
    goal: int | None
    """``None``: tirar a meta."""


def parse_goal_command(text: str) -> GoalCommand | None:
    found = _SET.fullmatch(text)
    if found is not None:
        return GoalCommand(int(found["goal"]))
    return GoalCommand(None) if _REMOVE.fullmatch(text) else None
