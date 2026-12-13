from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorAcoesExecutadasSQL(ApagadorDadosPort):
    """Marcas de ``acoes_executadas`` cuja chave leva o id do usuário.

    As chaves feitas só do id da mensagem ficam: não identificam ninguém
    e impedem reprocessar a própria confirmação.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await self._sessao.execute(
            text("DELETE FROM acoes_executadas WHERE strpos(chave, :u) > 0"),
            {"u": str(titular.usuario_id)},
        )
