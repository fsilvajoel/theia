"""Resumo do fim do dia no jogo único: o que contou, o que fica e a turma. Sem cartões.

Só sai em dia com algo feito e para quem não desligou. Quem envia e garante o
"no máximo um" é o fechamento (``fechamento.py``).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.resumo import SqlSummaryPreference
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.desafios.casos_de_uso.view import ViewChallenges
from tehia.modulos.desafios.dominio.challenge import Phase
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.dias_ativos import load_streak
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err
from tehia.shared.streak import Streak

_MAX_TASKS: Final = 3
_MAX_DESCRIPTION: Final = 40
_RUNNING: Final = (Phase.OPEN, Phase.RUNNING)
_RESERVE: Final = text(
    "UPDATE usuarios SET resumo_ultimo_dia = :day WHERE id = :user AND resumo_noturno "
    "AND (resumo_ultimo_dia IS NULL OR resumo_ultimo_dia < :day) RETURNING id"
)
_RELEASE: Final = text(
    "UPDATE usuarios SET resumo_ultimo_dia = :previous "
    "WHERE id = :user AND resumo_ultimo_dia = :day"
)


@dataclass(frozen=True, slots=True)
class GroupLine:
    """Só existe com 4 ou mais no grupo (a regra do total)."""

    topic: str
    total: int
    goal: int


@dataclass(frozen=True)
class SummaryData:
    day: date
    active: frozenset[date]
    streak: Streak
    points: int
    pending: Sequence[str]
    group: GroupLine | None


def _render(texts: Textos, key: str, **variables: str) -> str:
    rendered = texts.renderizar(ChaveTexto(key), variables)
    if isinstance(rendered, Err):
        raise RuntimeError(rendered.erro.codigo)
    return rendered.valor


def _short(description: str) -> str:
    clean = " ".join(description.split()).rstrip(".;,")
    if len(clean) <= _MAX_DESCRIPTION:
        return clean
    return clean[: _MAX_DESCRIPTION - 1].rstrip() + "…"


def build_summary(texts: Textos, data: SummaryData) -> str | None:
    """``None`` em dia sem nada feito: não há cobrança."""
    if data.day not in data.active:
        return None
    streak = str(data.streak.current)
    if data.points:
        first = _render(
            texts, "resumo_dia.contou_pontos", pontos=str(data.points), sequencia=streak
        )
    else:
        first = _render(texts, "resumo_dia.contou", sequencia=streak)
    lines = [first]
    if data.streak.rescued_today:
        lines.append(_render(texts, "jogo_unico.resgate_feito", sequencia=streak))
    elif data.streak.joker_held:
        lines.append(_render(texts, "resumo_dia.aviso_coringa"))
    if data.pending:
        shown = "; ".join(_short(item) for item in data.pending[:_MAX_TASKS])
        rest = len(data.pending) - _MAX_TASKS
        if rest > 0:
            lines.append(
                _render(
                    texts,
                    "pontuacao.resumo.para_amanha_mais",
                    tarefas=shown,
                    quantidade=str(rest),
                )
            )
        else:
            lines.append(_render(texts, "pontuacao.resumo.para_amanha", tarefas=shown))
    if data.group is not None:
        lines.append(
            _render(
                texts,
                "resumo_dia.turma",
                assunto=_render(texts, f"desafios.whatsapp.assunto_{data.group.topic}"),
                total=str(data.group.total),
                meta=str(data.group.goal),
            )
        )
    lines.append(_render(texts, "resumo_dia.saida"))
    return "\n".join(lines)


class SqlDailySummary:
    """Junta os dados de uma pessoa no Postgres; só grava a reserva do envio do dia."""

    def __init__(self, engine: AsyncEngine, session: AsyncSession) -> None:
        self._engine = engine
        self._session = session

    async def enabled(self, user_id: UsuarioId) -> bool:
        return await SqlSummaryPreference(self._session).summary_enabled(user_id)

    async def reserve(self, user_id: UsuarioId, day: date) -> bool:
        found = await self._session.execute(_RESERVE, {"user": user_id, "day": day})
        return found.scalar_one_or_none() is not None

    async def release(self, user_id: UsuarioId, day: date) -> None:
        values = {"user": user_id, "day": day, "previous": day - timedelta(days=1)}
        await self._session.execute(_RELEASE, values)

    async def data(
        self, user_id: UsuarioId, day: date, now: datetime, pending: Sequence[str]
    ) -> SummaryData:
        days = SqlActiveDays(self._session)
        active = (await days.days_by_user([user_id], date.min, day))[user_id]
        return SummaryData(
            day=day,
            active=active,
            streak=await load_streak(days, user_id, active, day),
            points=await days.points_on(user_id, day),
            pending=pending,
            group=await self._group(user_id, now),
        )

    async def _group(self, user_id: UsuarioId, now: datetime) -> GroupLine | None:
        # Sessão própria: a leitura do grupo pede uma transação ainda sem consultas.
        async with AsyncSession(self._engine) as session:
            view = ViewChallenges(SqlChallengeRepository(session), SqlActiveDays(session))
            for card in await view.home(user_id, now):
                if (
                    card.phase in _RUNNING
                    and card.group_total is not None
                    and card.group_goal is not None
                ):
                    return GroupLine(card.topic.value, card.group_total, card.group_goal)
        return None
