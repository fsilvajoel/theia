"""Porta dos dias ativos: dias e pontos de cada pessoa, sem tarefa nem assunto."""

from collections.abc import Sequence
from datetime import date
from typing import Protocol

from tehia.shared.ids import UsuarioId


class ActiveDaysPort(Protocol):
    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        """Dias ativos de ``since`` a ``until``, inclusive.

        Toda pessoa pedida aparece no resultado; sem dia ativo, com conjunto vazio.
        """
        ...

    async def heavy_days(self, user_id: UsuarioId, until: date) -> frozenset[date]:
        """Dias, até ``until``, com tarefa concluída de peso 3 ou mais (valem o resgate)."""
        ...

    async def points_on(self, user_id: UsuarioId, day: date) -> int:
        """Soma dos pesos concluídos no dia. Só a própria pessoa pode ver."""
        ...
