"""Montagem do caso de uso de conclusão de tarefa com resgate de sequência."""

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.daily_goal import SqlDailyGoal
from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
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
from tehia.shared.dias_ativos import ActiveProgress, celebration, load_streak
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.daily_goal import DailyGoalPort
from tehia.shared.portas.dias_ativos import ActiveDaysPort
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

    def __init__(
        self,
        complete_task: ConcluirTarefaCasoDeUso,
        days: RepositorioDias,
        active_days: ActiveDaysPort | None = None,
        goals: DailyGoalPort | None = None,
    ) -> None:
        """``active_days`` só no jogo único; ``goals`` só com a meta diária ligada."""
        self._complete_task = complete_task
        self._days = days
        self._active_days = active_days
        self._goals = goals
        self._suggest_goal = SugerirMetaCasoDeUso(days)

    async def _active(self, user_id: UsuarioId, today: date) -> frozenset[date]:
        if self._active_days is None:
            return frozenset()
        found = await self._active_days.days_by_user([user_id], date.min, today)
        return found[user_id]

    async def concluir(self, pedido: PedidoConclusao) -> CompletionProgress | None:
        today = date.fromisoformat(dia_local(pedido.agora, pedido.fuso))
        before = await self._active(pedido.usuario_id, today)
        streak_before = (
            None
            if self._active_days is None
            else await load_streak(self._active_days, pedido.usuario_id, before, today)
        )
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
        active = None
        if self._active_days is not None and streak_before is not None:
            after = await self._active(pedido.usuario_id, today)
            streak = await load_streak(self._active_days, pedido.usuario_id, after, today)
            active = ActiveProgress(
                total=len(after),
                streak=streak.current,
                celebration=celebration(len(before), len(after), did_something=True),
                points=balance.valor.pontos_do_dia,
                # O aviso do coringa sai só na primeira coisa do dia.
                joker_held=streak.joker_held and today not in before,
                rescued=streak.rescued_today and not streak_before.rescued_today,
                goal=None
                if self._goals is None
                else await self._goals.daily_goal(pedido.usuario_id),
            )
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
            active=active,
        )


def montar_reminder_completion(
    sessao: AsyncSession,
    relogio: RelogioPort,
    *,
    single_game: bool = False,
    daily_goal: bool = False,
) -> ScoringReminderCompletion:
    return ScoringReminderCompletion(
        montar_concluir_tarefa(sessao, relogio),
        RepositorioDiasSqlAlchemy(sessao),
        SqlActiveDays(sessao) if single_game else None,
        SqlDailyGoal(sessao) if single_game and daily_goal else None,
    )
