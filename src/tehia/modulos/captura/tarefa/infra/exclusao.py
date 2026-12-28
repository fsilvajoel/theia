from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo, UndoRecordModel
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados


class ApagadorTarefasSQL(ApagadorDadosPort):
    """Tabelas ``tarefas`` e ``acoes_desfazer``."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        await self._sessao.execute(
            delete(UndoRecordModel).where(UndoRecordModel.usuario_id == titular.usuario_id)
        )
        await self._sessao.execute(
            delete(TarefaModelo).where(TarefaModelo.usuario_id == titular.usuario_id)
        )
