"""Fiação da cobrança: provedor, banco, liberação do desafio e a conferência periódica."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Final
from uuid import UUID

import httpx
import structlog
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.pagamento.mercado_pago import MercadoPagoPayments
from tehia.modulos.cobranca.casos_de_uso.charges import ChargeService
from tehia.modulos.cobranca.dominio.charge import ChargeStatus
from tehia.modulos.cobranca.infra.repository import SqlChargeRepository
from tehia.modulos.cobranca.providers.repository import (
    BillableChallenge,
    ChallengeBilling,
    ChargeWork,
)
from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort

TASK_NAME: Final = "tehia.apps.worker.charges.conferir_cobrancas"
CRON: Final = "*/15 * * * *"
_TIMEOUT_SECONDS: Final = 10.0


def _billable(challenge: Challenge | None) -> BillableChallenge | None:
    if challenge is None:
        return None
    return BillableChallenge(challenge.owner_id, challenge.released)


class SqlChallengeBilling(ChallengeBilling):
    """A cobrança sobre os desafios; a liberação é a mesma do comando manual."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repository = SqlChallengeRepository(session)
        # Liberar e desfazer não usam o segredo do convite.
        self._manage = ManageChallenges(self._repository, "", SqlActiveDays(session))

    async def lock_account(self, user_id: UsuarioId) -> bool:
        found = await self._session.execute(
            text("SELECT id FROM usuarios WHERE id = :user FOR SHARE"), {"user": user_id}
        )
        return found.scalar_one_or_none() is not None

    async def peek(self, challenge_id: UUID) -> BillableChallenge | None:
        return _billable(await self._repository.get(ChallengeId(challenge_id)))

    async def lock(self, challenge_id: UUID) -> BillableChallenge | None:
        return _billable(await self._repository.get(ChallengeId(challenge_id), lock=True))

    async def release(self, challenge_id: UUID, now: datetime) -> None:
        code = await self._repository.release_code(ChallengeId(challenge_id))
        await self._manage.release(code, now)

    async def revoke(self, challenge_id: UUID) -> None:
        await self._manage.revoke(ChallengeId(challenge_id))

    async def find_by_code(self, code: str) -> UUID | None:
        challenge = await self._repository.lock_by_release_code(code.strip().upper())
        return None if challenge is None else challenge.id


@dataclass(frozen=True, slots=True)
class Charging:
    """A cobrança montada, com o que precisa ser fechado junto."""

    service: ChargeService
    payments: MercadoPagoPayments
    client: httpx.AsyncClient


def build_charging(
    settings: Settings, sessions: async_sessionmaker[AsyncSession], clock: RelogioPort
) -> Charging | None:
    """``None`` sem as três variáveis do provedor; não depende de ``COBRANCA_ATIVA``."""
    token = settings.MERCADO_PAGO_TOKEN
    secret = settings.MERCADO_PAGO_SEGREDO_AVISO
    notice_url = settings.MERCADO_PAGO_URL_AVISO.strip()
    if token is None or secret is None or not notice_url:
        return None

    @asynccontextmanager
    async def scope() -> AsyncIterator[ChargeWork]:
        async with sessions() as session, session.begin():
            yield ChargeWork(SqlChargeRepository(session), SqlChallengeBilling(session))

    client = httpx.AsyncClient(timeout=_TIMEOUT_SECONDS)
    payments = MercadoPagoPayments(
        client, token.get_secret_value(), secret.get_secret_value(), notice_url
    )
    return Charging(ChargeService(scope, payments, clock), payments, client)


async def check_open_charges(service: ChargeService) -> None:
    """Uma a uma; a falha de uma não para as outras."""
    for charge_id in await service.open_charge_ids():
        try:
            await service.reconcile(charge_id)
        except Exception as error:
            # Só o tipo: a mensagem do erro não vai para o log.
            structlog.get_logger().warning("cobranca.conferencia_falhou", tipo=type(error).__name__)
    for charge_id in await service.pending_refund_ids():
        try:
            if await service.follow_refund(charge_id) is not ChargeStatus.REFUNDED:
                structlog.get_logger().warning("cobranca.devolucao_pendente", id=str(charge_id))
        except Exception as error:
            structlog.get_logger().warning("cobranca.conferencia_falhou", tipo=type(error).__name__)


def register_charge_check(app: App, service: ChargeService) -> None:
    @app.periodic(cron=CRON)
    @app.task(name=TASK_NAME, queue="default", queueing_lock=TASK_NAME, lock=TASK_NAME)
    async def conferir_cobrancas(timestamp: int) -> None:
        await check_open_charges(service)
