from dataclasses import dataclass
from datetime import date

from tehia.modulos.pontuacao.casos_de_uso.meta import SugerirMetaCasoDeUso, SugerirMetaIn
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.modulos.pontuacao.providers.progresso import (
    ConsultaProgresso,
    ProgressoDia,
    SequenceReader,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.tempo import dia_local


@dataclass(frozen=True, slots=True)
class ConsultarProgressoIn:
    usuario_id: UsuarioId
    fuso: str


class ConsultarProgressoCasoDeUso:
    """Progresso de hoje (no fuso da pessoa), lido só do livro-razão."""

    def __init__(self, consulta: ConsultaProgresso, relogio: RelogioPort) -> None:
        self._consulta = consulta
        self._relogio = relogio

    async def executar(self, entrada: ConsultarProgressoIn) -> ProgressoDia:
        hoje = dia_local(self._relogio.agora(), entrada.fuso)
        return await self._consulta.progresso_do_dia(entrada.usuario_id, hoje)


@dataclass(frozen=True, slots=True)
class ProgressSummary:
    points_today: int
    daily_goal: int
    completed_today: int
    current_streak: int
    longest_streak: int


class ShowProgressUseCase:
    """Pontos, meta, concluídas e sequências de hoje, no fuso da pessoa. Só leitura.

    Sem meta escolhida, vale a sugerida pelo histórico, sem gravá-la.
    """

    def __init__(
        self,
        progress: ConsultaProgresso,
        days: RepositorioDias,
        streaks: SequenceReader,
        clock: RelogioPort,
    ) -> None:
        self._progress = progress
        self._days = days
        self._streaks = streaks
        self._clock = clock
        self._suggest_goal = SugerirMetaCasoDeUso(days)

    async def execute(self, user_id: UsuarioId, timezone: str) -> ProgressSummary:
        today = date.fromisoformat(dia_local(self._clock.agora(), timezone))
        done = await self._progress.progresso_do_dia(user_id, today.isoformat())
        day = await self._days.por_dia(user_id, today)
        goal = (
            day.meta
            if day is not None
            else await self._suggest_goal.executar(SugerirMetaIn(user_id, today))
        )
        streak = await self._streaks.read(user_id)
        return ProgressSummary(
            points_today=done.pontos,
            daily_goal=goal,
            completed_today=done.tarefas_concluidas,
            current_streak=streak.atual,
            longest_streak=streak.maior,
        )
