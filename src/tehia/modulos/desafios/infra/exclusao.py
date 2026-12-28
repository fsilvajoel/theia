"""APAGAR: sai de todos os desafios e deixa de constar como criador."""

from collections.abc import Sequence
from datetime import UTC, date, datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.desafios.casos_de_uso.participate import leave_challenge
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados

# Todos os desafios que esta exclusão grava, travados de uma vez e na ordem do id (sem impasse).
_LOCK_AFFECTED = text(
    """
    SELECT id FROM desafios
     WHERE criador_id = :user
        OR id IN (SELECT desafio_id FROM participacoes WHERE usuario_id = :user)
     ORDER BY id
       FOR UPDATE
    """
)


class _Snapshot(ActiveDaysPort):
    """Dias lidos antes da primeira saída, que apaga marcações que também contam nos outros."""

    def __init__(self, days: dict[UsuarioId, frozenset[date]]) -> None:
        self._days = days

    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        return {
            user_id: frozenset(
                day for day in self._days.get(user_id, frozenset()) if since <= day <= until
            )
            for user_id in user_ids
        }


class ApagadorDesafiosSQL(ApagadorDadosPort):
    """Precisa rodar antes de apagarem as conclusões, que entram em ``departed_days``."""

    def __init__(self, sessao: AsyncSession, active_days: ActiveDaysPort) -> None:
        self._sessao = sessao
        self._active_days = active_days

    async def apagar(self, titular: TitularDados) -> None:
        """``leave_challenge`` em cada desafio, ``forget_creator`` e reações restantes."""
        user_id = titular.usuario_id
        repository = SqlChallengeRepository(self._sessao)
        # Trava a pessoa e depois os desafios.
        await repository.lock_user(user_id)
        await self._sessao.execute(_LOCK_AFFECTED, {"user": user_id})
        challenges = await repository.of_user(user_id)
        if challenges:
            days = await self._active_days.days_by_user(
                [user_id],
                min(item.starts_on for item in challenges),
                max(item.last_day for item in challenges),
            )
            snapshot = _Snapshot(days)
            now = datetime.now(UTC)
            for challenge in challenges:
                await leave_challenge(repository, snapshot, user_id, challenge.id, now)
        await repository.forget_creator(user_id)
        await self._sessao.execute(
            text("DELETE FROM reacoes WHERE usuario_id = :user"), {"user": user_id}
        )
