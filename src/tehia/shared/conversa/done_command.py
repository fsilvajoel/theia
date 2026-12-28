"""FIZ com número ("fiz 1"): o número só vale para a lista que acabou de ser mostrada."""

import re
from typing import Final

_DONE_WITH_NUMBER: Final = re.compile(r"(?:fiz|feito)\s+([0-9]{1,2})")
_BORDER_PUNCTUATION: Final = " .,!?;:¿¡"


def parse_done_number(text: str) -> str | None:
    """O número de uma mensagem que é só "fiz N" ou "feito N"; senão ``None``."""
    found = _DONE_WITH_NUMBER.fullmatch(text.strip(_BORDER_PUNCTUATION).casefold())
    return None if found is None else found.group(1)
