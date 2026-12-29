""" "Tira o pão", "apaga o dentista", "remove a 2": pedido de remover uma tarefa, lido por código.

O infinitivo fica de fora de propósito: "tirar o lixo" é uma tarefa nova.
"""

import re
from typing import Final

from tehia.shared.conversa.done_command import fold, name_words, parse_selection

_REMOVE: Final = re.compile(r"(?:tira|apaga|remove|exclui)\s+(?P<rest>.+)")
# "Risca" só remove quando fala da lista; sem isso é concluir.
_STRIKE_OFF: Final = re.compile(r"(?:risca|risque)\s+(?P<rest>.+\s+d[ae] (?:minha )?lista)")
_LIST_TAIL: Final = re.compile(r"\s+d[ae] (?:minha )?lista$")


def _target(text: str) -> str:
    """O que se pede para tirar; vazio se a mensagem é outra coisa."""
    folded = fold(text)
    found = _REMOVE.fullmatch(folded) or _STRIKE_OFF.fullmatch(folded)
    return "" if found is None else _LIST_TAIL.sub("", found.group("rest"))


def parse_remove(text: str) -> tuple[str, ...]:
    """Palavras que identificam a tarefa; vazio se a mensagem é outra coisa."""
    return name_words(_target(text))


def parse_remove_numbers(text: str) -> tuple[int, ...]:
    """Posições de "remove a 2"; só valem para uma lista mostrada."""
    return parse_selection(_target(text))
