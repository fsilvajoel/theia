"""Montagem do caso de uso de conclusão de tarefa com resgate de sequência."""

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.captura.tarefa.casos_de_uso.concluir_tarefa import (
    ConcluirTarefaCasoDeUso,
    ConcluirTarefaIn,
)
from tehia.modulos.captura.tarefa.dominio.tarefa import TarefaId
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.pontuacao.casos_de_uso.meta import SugerirMetaCasoDeUso, SugerirMetaIn
from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import RegistrarPontosCasoDeUso
from tehia.modulos.pontuacao.casos_de_uso.resgate import LivroPontosComResgate
from tehia.modulos.pontuacao.infra.repositorio import (
    PontuacaoRepositorioSqlAlchemy,
    RepositorioDiasSqlAlchemy,
    RepositorioSequenciasSqlAlchemy,
)
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.shared.portas.lembretes import (
    CompletionProgress,
    ConclusaoPorLembretePort,
    PedidoConclusao,
)
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local


def montar_concluir_tarefa(sessao: AsyncSession, relogio: RelogioPort) -> ConcluirTarefaCasoDeUso:
    """Monta o caso de uso de conclusão de tarefa com resgate de sequência.

    Usa ``RepositorioTarefasSQL`` para tarefas e ``LivroPontosComResgate``
    sobre ``RegistrarPontosCasoDeUso`` para o livro-razão com resgate.
    """
    tarefas = RepositorioTarefasSQL(sessao)
    pontos_base = RegistrarPontosCasoDeUso(PontuacaoRepositorioSqlAlchemy(sessao))
    pontos_com_resgate = LivroPontosComResgate(pontos_base, RepositorioSequenciasSqlAlchemy(sessao))
    return ConcluirTarefaCasoDeUso(tarefas, pontos_com_resgate, relogio)


class ScoringReminderCompletion(ConclusaoPorLembretePort):
    """O "Fiz" do lembrete conclui e pontua na mesma transição (TD-01)."""

    def __init__(self, complete_task: ConcluirTarefaCasoDeUso, days: RepositorioDias) -> None:
        self._complete_task = complete_task
        self._days = days
        self._suggest_goal = SugerirMetaCasoDeUso(days)

    async def concluir(self, pedido: PedidoConclusao) -> CompletionProgress | None:
        balance = await self._complete_task.executar(
            ConcluirTarefaIn(
                usuario_id=pedido.usuario_id,
                tarefa_id=TarefaId(pedido.tarefa_id),
                fuso=pedido.fuso,
                mensagem_id=pedido.mensagem_id,
            )
        )
        if isinstance(balance, Err):
            return None
        today = date.fromisoformat(dia_local(pedido.agora, pedido.fuso))
        day = await self._days.por_dia(pedido.usuario_id, today)
        # Sem meta escolhida, vale a sugerida pelo histórico (a mesma do fechamento).
        goal = (
            day.meta
            if day is not None
            else await self._suggest_goal.executar(SugerirMetaIn(pedido.usuario_id, today))
        )
        return CompletionProgress(
            day_points=balance.valor.pontos_do_dia,
            day_goal=goal,
            streak_restored=balance.valor.sequencia_restaurada,
        )


def montar_reminder_completion(
    sessao: AsyncSession, relogio: RelogioPort
) -> ScoringReminderCompletion:
    return ScoringReminderCompletion(
        montar_concluir_tarefa(sessao, relogio), RepositorioDiasSqlAlchemy(sessao)
    )
