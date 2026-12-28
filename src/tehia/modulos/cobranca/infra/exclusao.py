"""APAGAR: a cobrança fica para a contabilidade, sem vínculo com a pessoa nem com o desafio."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorCobrancasSQL(ApagadorDadosPort):
    """Não chama o provedor: a conferência periódica cancela o que ficou aberto."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await self._sessao.execute(
            text(
                "UPDATE cobrancas SET usuario_id = NULL, desafio_id = NULL WHERE usuario_id = :user"
            ),
            {"user": titular.usuario_id},
        )
