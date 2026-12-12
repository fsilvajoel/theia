from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.eventos import EventoModelo
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorBancoSQL(ApagadorDadosPort):
    """Tabelas sem módulo dono: ``eventos``, ``mensagens_pendentes`` e ``agendamentos``.

    ``mensagens_recebidas`` fica: só guarda canal e id da mensagem, para
    deduplicar o webhook, e expira em 7 dias.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await self._sessao.execute(
            delete(EventoModelo).where(EventoModelo.usuario_id == titular.usuario_id)
        )
        await self._sessao.execute(
            text("DELETE FROM mensagens_pendentes WHERE canal = :c AND remetente = :t"),
            {"c": titular.canal, "t": titular.telefone},
        )
        await self._sessao.execute(
            text("DELETE FROM agendamentos WHERE strpos(chave, :u) > 0"),
            {"u": str(titular.usuario_id)},
        )
