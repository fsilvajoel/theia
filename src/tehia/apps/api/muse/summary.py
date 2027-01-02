"""``SummaryPort`` sobre o Postgres. Sem IA: só a preferência da própria pessoa."""

from datetime import time
from typing import Final

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.resumo import SqlSummaryPreference
from tehia.apps.api.trava_conta import lock_account
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err

from .contracts import DailySummaryOutput, MuseUser, SummaryPort

_QUESTION: Final = "resumo_dia.pergunta"
_ON: Final = "muse.ferramentas.resumo_ligado"
_OFF: Final = "muse.ferramentas.resumo_desligado"


class SqlMuseSummary(SummaryPort):
    def __init__(self, engine: AsyncEngine, clock: RelogioPort, texts: Textos) -> None:
        self._engine = engine
        self._clock = clock
        self._texts = texts

    def _text(self, key: str, at: time) -> str:
        result = self._texts.renderizar(key, {"hora": f"{at:%H:%M}"})
        if isinstance(result, Err):
            raise RuntimeError(f"texto ausente: {key}")
        return result.valor

    async def question(self, user: MuseUser) -> str | None:
        async with AsyncSession(self._engine) as session, session.begin():
            preference = SqlSummaryPreference(session)
            if not await preference.claim_question(user.user_id, self._clock.agora()):
                return None
            return self._text(_QUESTION, (await preference.choice(user.user_id)).at)

    async def set_daily_summary(
        self, user: MuseUser, on: bool, at: time | None
    ) -> DailySummaryOutput:
        async with AsyncSession(self._engine) as session, session.begin():
            if not await lock_account(session, user.user_id):
                raise RuntimeError("conta inexistente")
            preference = SqlSummaryPreference(session)
            await preference.set_summary(user.user_id, on)
            if on and at is not None:
                await preference.set_time(user.user_id, at)
            chosen = (await preference.choice(user.user_id)).at
        message = self._text(_ON if on else _OFF, chosen)
        return DailySummaryOutput(message=message, on=on, time=f"{chosen:%H:%M}")
