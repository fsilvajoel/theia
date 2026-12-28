"""Limpeza da cópia de mensagens do canal: por prazo e a pedido do APAGAR.

Só registrada com ``EVOLUTION_LIMPEZA_ATIVA``. Os logs levam contagens e o tipo do
erro, nunca telefone nem conteúdo.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final, Protocol
from uuid import UUID

import structlog
from procrastinate import App

from tehia.adaptadores.banco.channel_erasures import PendingErasure
from tehia.shared.portas.channel_copies import ChannelCopiesPort
from tehia.shared.portas.relogio import RelogioPort

ERASURE_TASK: Final = "tehia.apps.worker.channel_copies.erase_requested"
EXPIRY_TASK: Final = "tehia.apps.worker.channel_copies.erase_expired"
ERASURE_CRON: Final = "*/5 * * * *"
EXPIRY_CRON: Final = "40 * * * *"
# Espera a resposta de confirmação do APAGAR ser enviada (e copiada) antes de apagar.
GRACE: Final = timedelta(minutes=5)
_MAX_RETENTION_DAYS: Final = 365


def parse_retention_days(raw: str) -> int | None:
    """De 1 a 365 dias; o resto é inválido. Um dia já cobre a fila de entrada (24 h)."""
    value = raw.strip()
    if not (value.isascii() and value.isdigit()):
        return None
    days = int(value)
    return days if 1 <= days <= _MAX_RETENTION_DAYS else None


class PendingErasuresPort(Protocol):
    async def due(self, requested_until: datetime) -> list[PendingErasure]: ...

    async def conclude(self, erasure_id: UUID) -> None: ...


@dataclass(frozen=True, slots=True)
class ChannelCopyCleanup:
    copies: ChannelCopiesPort | None
    """``None``: limpeza ligada sem o banco configurado; nada é apagado."""
    pending: PendingErasuresPort
    retention_days: int | None
    clock: RelogioPort

    async def erase_expired(self) -> None:
        log = structlog.get_logger()
        if self.copies is None or self.retention_days is None:
            log.warning("channel_copies.not_configured", task="expiry")
            return
        cutoff = self.clock.agora() - timedelta(days=self.retention_days)
        try:
            erased = await self.copies.erase_older_than(cutoff)
        except Exception as error:  # a mensagem do erro pode citar dados
            log.error("channel_copies.expiry_failed", tipo=type(error).__name__)
            return
        log.info("channel_copies.expired", quantidade=erased)

    async def erase_requested(self) -> None:
        """A pendência só sai depois de apagar: a falha fica para a próxima rodada."""
        log = structlog.get_logger()
        requests = await self.pending.due(self.clock.agora() - GRACE)
        if not requests:
            return
        if self.copies is None:
            log.warning("channel_copies.not_configured", task="erasure")
            return
        for request in requests:
            try:
                # O limite de data poupa um cadastro novo do mesmo número.
                await self.copies.erase_holder(request.phone, request.requested_at + GRACE)
            except Exception as error:
                log.error("channel_copies.erasure_failed", tipo=type(error).__name__)
                continue
            await self.pending.conclude(request.id)


def register_channel_copies(app: App, cleanup: ChannelCopyCleanup) -> None:
    @app.periodic(cron=ERASURE_CRON)
    @app.task(name=ERASURE_TASK, queue="default", queueing_lock=ERASURE_TASK, lock=ERASURE_TASK)
    async def erase_requested_copies(timestamp: int) -> None:
        await cleanup.erase_requested()

    @app.periodic(cron=EXPIRY_CRON)
    @app.task(name=EXPIRY_TASK, queue="default", queueing_lock=EXPIRY_TASK, lock=EXPIRY_TASK)
    async def erase_expired_copies(timestamp: int) -> None:
        await cleanup.erase_expired()
