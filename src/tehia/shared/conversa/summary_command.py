"""Reconhece ``RESUMO 20:00``. Só vale a mensagem inteira."""

import re
from dataclasses import dataclass
from datetime import time
from typing import Final

from tehia.shared.portas.resumo import valid_summary_time

_SET: Final = re.compile(
    r"\s*resumo\s+(?:(?:às|as)\s+)?(?P<hour>\d{1,2})(?:\s*(?::|h)\s*(?P<minute>\d{2})?)?[.!\s]*",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class SummaryCommand:
    at: time | None
    """``None``: horário fora do que se pode escolher."""


def parse_summary_command(text: str) -> SummaryCommand | None:
    found = _SET.fullmatch(text)
    if found is None:
        return None
    hour, minute = int(found["hour"]), int(found["minute"] or 0)
    if hour > 23 or minute > 59:
        return SummaryCommand(None)
    at = time(hour, minute)
    return SummaryCommand(at if valid_summary_time(at) else None)
