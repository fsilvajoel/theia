"""Números do card de retrospectiva e os textos que ele mostra."""

import re
from dataclasses import dataclass

# Só letras latinas (as que a fonte desenha), números e "_".
_NICKNAME = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]{3,20}")

# Abaixo disso a semana é tratada como fraca e o card fala em recomeço.
_WEAK_WEEK_LIMIT = 5


@dataclass(frozen=True)
class CardNumbers:
    """Somente números agregados e, se houver, o apelido."""

    challenge_day: int
    tasks_done: int
    days_on_goal: int
    best_streak: int
    nickname: str | None = None

    def __post_init__(self) -> None:
        if self.nickname is not None and not _NICKNAME.fullmatch(self.nickname):
            raise ValueError("O apelido aceita de 3 a 20 letras, números e _.")


def _plural(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def _message(tasks_done: int) -> str:
    if tasks_done == 0:
        return "Recomeçar também conta."
    if tasks_done < _WEAK_WEEK_LIMIT:
        return "Todo recomeço vale."
    return "Você fez acontecer."


def card_lines(numbers: CardNumbers) -> tuple[str, ...]:
    """Textos do card, em ordem fixa. O apelido, quando existe, vem por último."""
    lines = (
        "tehia",
        f"Dia {numbers.challenge_day} do desafio",
        _plural(numbers.tasks_done, "coisa feita", "coisas feitas"),
        _message(numbers.tasks_done),
        _plural(numbers.days_on_goal, "dia na meta", "dias na meta"),
        f"Maior sequência: {_plural(numbers.best_streak, 'dia', 'dias')}",
        "Lembra junto. Sem culpa.",
    )
    if numbers.nickname is None:
        return lines
    return (*lines, f"Retrospectiva de {numbers.nickname}")
