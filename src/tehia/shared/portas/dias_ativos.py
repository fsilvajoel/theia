"""Porta dos dias ativos: só o conjunto de dias de cada pessoa, sem tarefa nem assunto."""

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
