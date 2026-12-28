"""Reconhecer a mensagem ``LIGAR <código>``. Sem I/O."""

import re
import unicodedata
from typing import Final

from tehia.shared.credenciais import LINK_CODE_ALPHABET

# Nome do fluxo que o roteador e a etapa de opção conhecem.
LINK_FLOW: Final = "ligar_whatsapp"

# ASCII: sem a flag, letras como "ſ" passariam por "s".
_COMMAND: Final = re.compile(r"ligar +([a-z0-9]{4})-?([a-z0-9]{4})", re.ASCII | re.IGNORECASE)


def parse_link_command(text: str) -> str | None:
    """Código em maiúsculas se a mensagem inteira é o comando; senão ``None``.

    Espaços e pontuação nas pontas não contam: o código não pode virar tarefa nem ir à IA.

    Aceita ``ligar`` em qualquer caixa e um hífen no meio do código. O código tem 8
    caracteres de ``shared.credenciais.LINK_CODE_ALPHABET``, com ao menos uma letra e um
    dígito: "ligar dentista" e um telefone não são o comando.
    """
    body = text.strip()
    while body and (body[-1].isspace() or unicodedata.category(body[-1]).startswith("P")):
        body = body[:-1]
    found = _COMMAND.fullmatch(body)
    if found is None:
        return None
    code = "".join(found.groups()).upper()
    if not set(code) <= set(LINK_CODE_ALPHABET):
        return None
    if not any(c.isalpha() for c in code) or not any(c.isdigit() for c in code):
        return None
    return code
