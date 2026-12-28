"""Aviso "me avise quando alguém começar": reserva, confirma e só então envia."""

from collections.abc import Sequence
from typing import Final

import structlog
from procrastinate import App
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.modulos.salas.casos_de_uso.notify import RoomNotices
from tehia.modulos.salas.dominio.notice import OutgoingNotice
from tehia.modulos.salas.infra.notices import SqlNoticeRepository
from tehia.shared.portas.email import EmailPort
from tehia.shared.portas.relogio import RelogioPort

TASK_NAME: Final = "tehia.apps.worker.salas_avisos.enviar_avisos_salas"
CRON: Final = "* * * * *"


async def deliver(notices: Sequence[OutgoingNotice], email: EmailPort) -> int:
    """Envia um a um; falha não para os outros nem é repetida. Devolve quantos saíram."""
    sent = 0
    for notice in notices:
        try:
            await email.send(notice.to, notice.subject, notice.body)
        except Exception as error:
            # Só o tipo: a mensagem do erro pode citar o e-mail ou o token.
            structlog.get_logger().warning("salas.aviso_falhou", error=type(error).__name__)
        else:
            sent += 1
    return sent


async def send_room_notices(
    engine: AsyncEngine, email: EmailPort, secret: str, base_url: str, clock: RelogioPort
) -> int:
    async with AsyncSession(engine) as session:
        service = RoomNotices(SqlNoticeRepository(session), secret)
        notices = await service.claim_due(clock.agora(), base_url)
        await session.commit()
    # Fora da transação: a reserva já vale, e o SMTP lento não segura trava nenhuma.
    return await deliver(notices, email)


def register_room_notices(
    app: App,
    engine: AsyncEngine,
    email: EmailPort,
    secret: str,
    base_url: str,
    clock: RelogioPort,
) -> None:
    @app.periodic(cron=CRON)
    @app.task(name=TASK_NAME, queue="default", queueing_lock=TASK_NAME, lock=TASK_NAME)
    async def enviar_avisos_salas(timestamp: int) -> None:
        await send_room_notices(engine, email, secret, base_url, clock)
