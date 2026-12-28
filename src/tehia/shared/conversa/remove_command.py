""" "Tira o pão", "apaga o dentista": pedido de remover uma tarefa, lido por código.

O infinitivo fica de fora de propósito: "tirar o lixo" é uma tarefa nova.
"""

import re
from typing import Final

from tehia.shared.conversa.done_command import fold, name_words

_REMOVE: Final = re.compile(r"(?:tira|apaga|remove|exclui)\s+(?P<rest>.+)")
_LIST_TAIL: Final = re.compile(r"\s+d[ae] (?:minha )?lista$")


def parse_remove(text: str) -> tuple[str, ...]:
    """Palavras que identificam a tarefa; vazio se a mensagem é outra coisa."""
    found = _REMOVE.fullmatch(fold(text))
    if found is None:
        return ()
    return name_words(_LIST_TAIL.sub("", found.group("rest")))
