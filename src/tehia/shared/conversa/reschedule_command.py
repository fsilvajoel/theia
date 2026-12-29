""" "Muda o dentista pra sexta": pedido de remarcar, lido por código.

Sem a IA de conversa não há como remarcar; isto só serve para avisar em vez de anotar.
O infinitivo fica de fora de propósito: "mudar a senha do banco" é uma tarefa nova.
"""

import re
from dataclasses import dataclass
from typing import Final

from tehia.shared.conversa.done_command import fold, name_words

# O novo horário: só formas de tempo, para "passa o cartão pro João" não entrar.
_DAY: Final = (
    r"(?:hoje|amanha|depois|mais tarde|(?:segunda|terca|quarta|quinta|sexta)(?:[- ]feira)?"
    r"|sabado|domingo|fim de semana|semana|mes|dia \d{1,2}|\d{1,2}(?:/\d{1,2}|h\d{0,2}|:\d\d))"
)
_WHEN: Final = (
    rf"(?:(?:pra|para|pro|pras|pros)(?: [ao])?(?: proxim[ao])? (?:{_DAY}|\d{{1,2}}\b)"
    rf"|(?:pra|para) as \d{{1,2}}|as \d{{1,2}}|n[ao](?: proxim[ao])? {_DAY}|{_DAY})(?:\b.*)?"
)
_MOVE: Final = re.compile(rf"(?:muda|mude|adia|adie|remarca|remarque) (?P<name>.+?)(?: {_WHEN})?")
# "Passa" sozinho é recado ou tarefa ("passa no mercado"): exige o novo horário.
_PASS: Final = re.compile(rf"(?:passa|passe) (?!n[ao] )(?P<name>.+?) {_WHEN}")
_TIME_NOUN: Final = re.compile(r"(?:o )?(?:horario|dia|data) d[eoa] ")


@dataclass(frozen=True, slots=True)
class Reschedule:
    words: tuple[str, ...]
    """Para comparar com as pendentes: sem acento."""
    name: str
    """As mesmas palavras como a pessoa escreveu."""


def parse_reschedule(text: str) -> Reschedule | None:
    """``None`` quando a mensagem não pede para remarcar uma tarefa pelo nome."""
    folded = fold(text)
    found = _MOVE.fullmatch(folded) or _PASS.fullmatch(folded)
    if found is None:
        return None
    words = name_words(_TIME_NOUN.sub("", found.group("name")))
    if not words:
        return None
    written = {fold(token): token.strip(" .,!?;:") for token in text.split()}
    return Reschedule(words, " ".join(written.get(word, word) for word in words))
