"""Une as fontes de dia ativo no Postgres."""

from collections.abc import Sequence
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort


class SqlActiveDays(ActiveDaysPort):
    """Tarefas concluídas (``pontos_eventos``) e marcações de desafio (``marcacoes``)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        """Ver ``ActiveDaysPort``: um dia com as duas fontes conta uma vez só."""
        raise NotImplementedError
