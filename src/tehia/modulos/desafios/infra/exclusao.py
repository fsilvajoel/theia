"""APAGAR: sai de todos os desafios e deixa de constar como criador."""

from datetime import UTC, datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.desafios.casos_de_uso.participate import leave_challenge
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorDesafiosSQL(ApagadorDadosPort):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        """``leave_challenge`` em cada desafio, ``forget_creator`` e reações restantes."""
        user_id = titular.usuario_id
        repository = SqlChallengeRepository(self._sessao)
        # Trava a pessoa e depois os desafios, estes sempre na ordem do id (sem impasse).
        await repository.lock_user(user_id)
        now = datetime.now(UTC)
        for challenge_id in sorted(item.id for item in await repository.of_user(user_id)):
            await repository.get(challenge_id, lock=True)
            await leave_challenge(repository, user_id, challenge_id, now)
        await repository.forget_creator(user_id)
        await self._sessao.execute(
            text("DELETE FROM reacoes WHERE usuario_id = :user"), {"user": user_id}
        )
