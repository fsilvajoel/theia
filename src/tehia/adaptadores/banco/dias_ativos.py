"""Une as fontes de dia ativo no Postgres."""

from collections.abc import Sequence
from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort

# ``pontos_eventos.dia_local`` é texto AAAA-MM-DD (compara como texto, usando o índice);
# ``marcacoes.dia`` e ``dias_guardados.dia`` são DATE. O UNION conta cada dia uma vez.
_ACTIVE_DAYS = text(
    """
    SELECT usuario_id, CAST(dia_local AS date) AS dia
      FROM pontos_eventos
     WHERE usuario_id = ANY(:users) AND dia_local BETWEEN :since_text AND :until_text
     UNION
    SELECT usuario_id, dia
      FROM marcacoes
     WHERE usuario_id = ANY(:users) AND dia BETWEEN :since AND :until
     UNION
    SELECT usuario_id, dia
      FROM dias_guardados
     WHERE usuario_id = ANY(:users) AND dia BETWEEN :since AND :until
    """
)


class SqlActiveDays(ActiveDaysPort):
    """Tarefas concluídas e marcações de desafio, inclusive as guardadas ao sair de um."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        """Ver ``ActiveDaysPort``: um dia com as duas fontes conta uma vez só."""
        days: dict[UsuarioId, set[date]] = {user_id: set() for user_id in user_ids}
        if days:
            result = await self._session.execute(
                _ACTIVE_DAYS,
                {
                    "users": list(days),
                    "since": since,
                    "until": until,
                    "since_text": since.isoformat(),
                    "until_text": until.isoformat(),
                },
            )
            for row in result.mappings():
                days[UsuarioId(row["usuario_id"])].add(row["dia"])
        return {user_id: frozenset(found) for user_id, found in days.items()}
