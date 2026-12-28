"""Telefone e e-mail viram marcadores antes de qualquer envio à IA."""

import re
from typing import Final

_EMAIL: Final = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE: Final = re.compile(
    r"(?<![\w-])(?:\+?55[\s-]?)?(?:\(\d{2}\)|\d{2})?[\s-]?9?\d{4}[\s-]?\d{4}(?![\w-])"
)


def pseudonimizar(texto: str) -> str:
    """Troca e-mails por ``[EMAIL]`` e telefones por ``[TELEFONE]``."""
    without_email = _EMAIL.sub("[EMAIL]", texto)
    return _PHONE.sub("[TELEFONE]", without_email)
