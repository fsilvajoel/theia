"""Dias seguidos do jogo único: coringa e resgate recalculados a cada leitura. Sem I/O."""

from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import date, timedelta

from tehia.shared.sequencia import EstadoSequencia, Situacao, fechar_dia, resgatar, semana_de


@dataclass(frozen=True, slots=True)
class Streak:
    current: int = 0
    longest: int = 0
    joker_held: bool = False
    """O coringa segurou o dia de ontem."""
    joker_available: bool = True
    """O coringa desta semana ainda não foi usado."""
    rescuable: int = 0
    """Dias que uma tarefa de peso 3 ou mais traz de volta hoje; 0 se não há o que resgatar."""
    rescued_today: bool = False


def streak_of(active: AbstractSet[date], heavy: AbstractSet[date], today: date) -> Streak:
    """Refaz a sequência desde o primeiro dia ativo.

    ``heavy`` são os dias com tarefa de peso 3 ou mais. O hoje sem atividade ainda
    não fechou: não conta nem quebra.
    """
    past = [day for day in active if day <= today]
    if not past:
        return Streak()
    state = EstadoSequencia()
    last = Situacao.SEM_SEQUENCIA
    day = min(past)
    while day < today or (day == today and today in active):
        if day in heavy:
            state = resgatar(state, day) or state
        closing = fechar_dia(state, day, day in active)
        state = closing.estado
        if day < today:
            last = closing.situacao
        day += timedelta(days=1)
    restored = resgatar(state, today)
    return Streak(
        current=state.atual,
        longest=state.maior,
        joker_held=last is Situacao.CORINGA,
        joker_available=state.coringa_usado_semana != semana_de(today),
        rescuable=0 if restored is None else state.antes_da_quebra,
        rescued_today=state.resgate_usado_em == today,
    )
