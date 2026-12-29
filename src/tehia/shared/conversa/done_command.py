"""O que a pessoa diz ter feito, lido por código: "fiz 1", "marca o pão como feito", "paguei a luz".

Número solto só vale para a lista que acabou de ser mostrada. Verbo no passado e "X feito"
só valem quando batem com uma tarefa pendente: conclusão não se desfaz.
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
_MARKED: Final = re.compile(r"(?:marca|marque) (?P<rest>.+?) como (?:feit[oa]|concluid[oa])s?")
_STRUCK: Final = re.compile(r"(?:risca|risque) (?P<rest>.+)")
# "Risca o pão da lista" é remover, que se desfaz.
_LIST_TAIL: Final = re.compile(r" d[ae] (?:minha )?lista$")
_SAID_DONE: Final = re.compile(r"(?P<rest>.+?)(?: ja)?(?: (?:ta|esta|foi))? feit[oa]s?")
_EVERYTHING: Final = frozenset({"tudo", "todas", "todos", "todas as tarefas"})
# Passado que não segue a regra, para o infinitivo.
_IRREGULAR_PAST: Final = {
    "dei": "dar",
    "fui": "ir",
    "li": "ler",
    "trouxe": "trazer",
    "vi": "ver",
}
# Antes do nome, não fazem parte dele: "a tarefa do dentista".
_GENERIC_NOUNS: Final = frozenset({"tarefa", "item"})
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
_SELECTION_FILLERS: Final = frozenset({"a", "o", "e", "os", "numero", "tarefa", "item"})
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
    """Sem número, nome nem "tudo", é um "já fiz" solto."""

    numbers: tuple[int, ...] = ()
    words: tuple[str, ...] = ()
    everything: bool = False
    """"Terminei tudo": só mostra a lista, nunca marca."""

    @property
    def bare(self) -> bool:
        return not self.numbers and not self.words and not self.everything


@dataclass(frozen=True, slots=True)
class PastDone:
    """ "Paguei a luz" ou "pão feito": sem tarefa que bata, a frase é outra coisa."""

    words: tuple[str, ...]
    verbs: frozenset[str] = frozenset()
    """Infinitivos possíveis do verbo dito; vazio em "X feito"."""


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
    if len(content) > 1 and content[0] in _GENERIC_NOUNS:
        content = content[1:]
    if len(content) > _MAX_NAME_WORDS or not all(w.isalpha() for w in content):
        return ()
    return content


def _command(rest: str) -> DoneCommand | None:
    """O que foi feito: tudo, posições ou um nome."""
    if rest in _EVERYTHING:
        return DoneCommand(everything=True)
    numbers = parse_selection(rest)
    if numbers:
        return DoneCommand(numbers=numbers)
    words = name_words(rest)
    return DoneCommand(words=words) if words else None


def parse_done(text: str) -> DoneCommand | None:
    """``None`` quando a mensagem inteira não é um aviso de tarefa feita."""
    folded = fold(text)
    if folded == _ALREADY_GONE:
        return DoneCommand()
    found = _DONE.fullmatch(folded)
    if found is not None:
        rest = found.group("rest")
        return DoneCommand() if rest is None else _command(rest)
    found = _MARKED.fullmatch(folded)
    if found is None and _LIST_TAIL.search(folded) is None:
        found = _STRUCK.fullmatch(folded)
    if found is not None:
        return _command(found.group("rest"))
    # "2 feito", "tudo feito". Com nome, "X feito" passa por ``parse_past_done``.
    said = _SAID_DONE.fullmatch(folded)
    command = None if said is None else _command(said.group("rest"))
    return None if command is None or command.words else command


def _infinitives(past: str) -> frozenset[str]:
    """Infinitivos possíveis de um verbo na primeira pessoa do passado."""
    if past in _IRREGULAR_PAST:
        return frozenset({_IRREGULAR_PAST[past]})
    if len(past) >= 4 and past.endswith("ei"):
        for ending, infinitive in (("guei", "gar"), ("quei", "car"), ("ei", "ar")):
            if past.endswith(ending):
                return frozenset({past.removesuffix(ending) + infinitive})
    if len(past) >= 3 and past.endswith("i"):
        return frozenset({past[:-1] + "er", past[:-1] + "ir"})
    return frozenset()


def parse_past_done(text: str) -> PastDone | None:
    """Aviso que só conclui se bater com uma pendente; pergunta nunca conclui."""
    if "?" in text or parse_done(text) is not None:
        return None
    folded = fold(text)
    said = _SAID_DONE.fullmatch(folded)
    if said is not None:
        words = name_words(said.group("rest"))
        return PastDone(words) if words else None
    verb, _, rest = folded.removeprefix("ja ").partition(" ")
    verbs = _infinitives(verb)
    words = name_words(rest)
    return PastDone(words, verbs) if verbs and words else None


def matching_past(past: PastDone, descriptions: list[str]) -> list[int]:
    """Posições com o mesmo verbo e todas as palavras ditas (só o plural pode diferir)."""
    found: list[int] = []
    for index, description in enumerate(descriptions):
        tokens = fold(description).split()
        if past.verbs:
            if not tokens or tokens[0] not in past.verbs:
                continue
            tokens = tokens[1:]
        singular = {t.removesuffix("s") for t in tokens}
        if all(word.removesuffix("s") in singular for word in past.words):
            found.append(index)
    return found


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
