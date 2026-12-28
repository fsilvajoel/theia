"""SQL do aviso de sessão."""

from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.salas.dominio.notice import NoticeCandidate
from tehia.modulos.salas.providers.repository import NoticeRepository
from tehia.shared.ids import UsuarioId


class SqlNoticeRepository(NoticeRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def is_on(self, user_id: UsuarioId) -> bool:
        raise NotImplementedError

    async def turn_on(self, user_id: UsuarioId, now: datetime) -> None:
        raise NotImplementedError

    async def turn_off(self, user_id: UsuarioId) -> None:
        raise NotImplementedError

    async def candidates(self, now: datetime) -> list[NoticeCandidate]:
        raise NotImplementedError

    async def claim(self, user_id: UsuarioId, day: date, now: datetime) -> bool:
        raise NotImplementedError

    async def purge(self, before: date) -> int:
        raise NotImplementedError
