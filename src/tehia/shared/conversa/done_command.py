"""O que a pessoa diz ter feito, lido por código: "fiz 1", "terminei a 2 e a 3", "já fiz o pão".

Número solto só vale para a lista que acabou de ser mostrada.
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Final

_DONE_WITH_NUMBER: Final = re.compile(r"(?:fiz|feito)\s+([0-9]{1,2})")
_BORDER_PUNCTUATION: Final = " .,!?;:¿¡"
_DONE: Final = re.compile(
    r"(?:ja )?(?:fiz|feito|feita|terminei|conclui|concluido|finalizei|acabei)(?: (?P<rest>.+))?"
)
_ALREADY_GONE: Final = "ja foi"
_ORDINALS: Final = {
    "primeira": 1,
    "primeiro": 1,
    "segunda": 2,
    "segundo": 2,
    "terceira": 3,
    "terceiro": 3,
    "quarta": 4,
    "quarto": 4,
    "quinta": 5,
    "quinto": 5,
}
# "as" fica de fora: "às 10" é horário, não o item 10.
_SELECTION_FILLERS: Final = frozenset({"a", "o", "e", "os", "numero"})
_NAME_FILLERS: Final = frozenset(
    "a o as os um uma do da de no na pro pra para ao meu minha".split()
)
# Com uma destas, a frase não é só o nome de uma tarefa.
_NOT_A_NAME: Final = frozenset(
    "e mas preciso tenho vou amanha hoje depois agora nao que nada tudo".split()
)
_MAX_NAME_WORDS: Final = 5


@dataclass(frozen=True, slots=True)
class DoneCommand:
    """Sem número nem nome, é um "já fiz" solto."""

    numbers: tuple[int, ...] = ()
    words: tuple[str, ...] = ()

    @property
    def bare(self) -> bool:
        return not self.numbers and not self.words


def fold(text: str) -> str:
    """Minúsculas, sem acento, pontuação das bordas nem espaço repetido."""
    decomposed = unicodedata.normalize("NFD", text.casefold())
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(plain.split()).strip(_BORDER_PUNCTUATION)


def parse_done_number(text: str) -> str | None:
    """O número de uma mensagem que é só "fiz N" ou "feito N"; senão ``None``."""
    found = _DONE_WITH_NUMBER.fullmatch(text.strip(_BORDER_PUNCTUATION).casefold())
    return None if found is None else found.group(1)


def parse_selection(text: str) -> tuple[int, ...]:
    """Posições citadas ("1.", "a primeira", "1 e 3"); vazio se há qualquer outra coisa."""
    tokens = [t for t in re.split(r"[\s,.]+", fold(text)) if t and t not in _SELECTION_FILLERS]
    numbers: list[int] = []
    for token in tokens:
        if token.isascii() and token.isdigit() and len(token) <= 2:
            numbers.append(int(token))
        elif token in _ORDINALS:
            numbers.append(_ORDINALS[token])
        else:
            return ()
    return tuple(dict.fromkeys(numbers))


def name_words(text: str) -> tuple[str, ...]:
    """Palavras que podem identificar uma tarefa pelo nome; vazio se a frase é outra coisa."""
    words = fold(text).split()
    if len(words) > _MAX_NAME_WORDS + 2 or any(w in _NOT_A_NAME for w in words):
        return ()
    content = tuple(w for w in words if w not in _NAME_FILLERS)
    if len(content) > _MAX_NAME_WORDS or not all(w.isalpha() for w in content):
        return ()
    return content


def parse_done(text: str) -> DoneCommand | None:
    """``None`` quando a mensagem inteira não é um aviso de tarefa feita."""
    folded = fold(text)
    if folded == _ALREADY_GONE:
        return DoneCommand()
    found = _DONE.fullmatch(folded)
    if found is None:
        return None
    rest = found.group("rest")
    if rest is None:
        return DoneCommand()
    numbers = parse_selection(rest)
    if numbers:
        return DoneCommand(numbers=numbers)
    words = name_words(rest)
    return DoneCommand(words=words) if words else None


def matching(words: tuple[str, ...], descriptions: list[str]) -> list[int]:
    """Posições das descrições que têm todas as palavras (aceita plural e flexão curta)."""

    def has(word: str, others: list[str]) -> bool:
        return any(o == word or (len(word) >= 4 and o.startswith(word)) for o in others)

    if not words:
        return []
    return [
        index
        for index, description in enumerate(descriptions)
        if all(has(word, fold(description).split()) for word in words)
    ]
