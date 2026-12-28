"""SQL das salas. Não consulta ``tarefas``, ``pontos_eventos`` nem ``dias``."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.salas.dominio.room import Answer, Mode, Presence, Room, RoomId
from tehia.modulos.salas.providers.repository import AttendedRoom, Membership, RoomRepository
from tehia.shared.ids import UsuarioId


class SqlRoomRepository(RoomRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_user(self, user_id: UsuarioId) -> None:
        raise NotImplementedError

    async def membership(
        self, user_id: UsuarioId, challenge_id: UUID, *, lock: bool = False
    ) -> Membership | None:
        raise NotImplementedError

    async def current_room(self, challenge_id: UUID, now: datetime) -> Room | None:
        raise NotImplementedError

    async def create_room(self, room: Room, now: datetime) -> bool:
        raise NotImplementedError

    async def enter(self, room: Room, user_id: UsuarioId, mode: Mode, now: datetime) -> bool:
        raise NotImplementedError

    async def leave(self, room_id: RoomId, user_id: UsuarioId) -> bool:
        raise NotImplementedError

    async def presences(self, room_id: RoomId) -> list[Presence]:
        raise NotImplementedError

    async def attended(self, room_id: RoomId, user_id: UsuarioId) -> AttendedRoom | None:
        raise NotImplementedError

    async def unanswered(
        self, user_id: UsuarioId, challenge_id: UUID, now: datetime, since: datetime
    ) -> list[AttendedRoom]:
        raise NotImplementedError

    async def answer(
        self, room_id: RoomId, user_id: UsuarioId, answer: Answer, now: datetime
    ) -> bool:
        raise NotImplementedError

    async def keep_day(self, user_id: UsuarioId, day: date) -> None:
        raise NotImplementedError

    async def has_mark(self, challenge_id: UUID, user_id: UsuarioId, day: date) -> bool:
        raise NotImplementedError
