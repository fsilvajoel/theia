"""Salas e avisos em memória, com a mesma semântica das portas.

As salas leem participação, marcações e dias guardados do ``FakeChallengeRepository``; a
presença de quem saiu do desafio some, como na cascata do banco.
"""

from dataclasses import dataclass, field, replace
from datetime import date, datetime
from uuid import UUID

from tehia.modulos.salas.dominio.notice import NoticeCandidate
from tehia.modulos.salas.dominio.room import (
    Answer,
    Mode,
    Presence,
    Room,
    RoomChallenge,
    RoomId,
)
from tehia.modulos.salas.providers.repository import (
    AttendedRoom,
    Membership,
    NoticeRepository,
    RoomRepository,
)
from tehia.shared.ids import UsuarioId
from tests.fakes.challenges import FakeChallengeRepository


@dataclass(frozen=True, slots=True)
class FakePresence:
    mode: Mode
    entered_at: datetime
    answer: Answer | None = None


@dataclass
class FakeRoomRepository(RoomRepository):
    challenges: FakeChallengeRepository
    rooms: dict[RoomId, Room] = field(default_factory=dict)
    present: dict[tuple[RoomId, UsuarioId], FakePresence] = field(default_factory=dict)

    async def lock_user(self, user_id: UsuarioId) -> None:
        return None

    async def membership(
        self, user_id: UsuarioId, challenge_id: UUID, *, lock: bool = False
    ) -> Membership | None:
        for key, members in self.challenges.joined.items():
            if key == challenge_id and user_id in members:
                challenge = self.challenges.stored[key].challenge
                return Membership(
                    RoomChallenge(
                        id=challenge.id,
                        topic=challenge.topic,
                        starts_on=challenge.starts_on,
                        duration=challenge.duration,
                        timezone=challenge.timezone,
                        released=challenge.released,
                    ),
                    members[user_id],
                )
        return None

    async def current_room(self, challenge_id: UUID, now: datetime) -> Room | None:
        return next(
            (
                room
                for room in self.rooms.values()
                if room.challenge_id == challenge_id
                and room.ends_at > now
                and self._occupied(room.id)
            ),
            None,
        )

    async def create_room(self, room: Room, now: datetime) -> bool:
        if await self.current_room(room.challenge_id, now) is not None:
            return False
        for old in list(self.rooms.values()):
            if old.challenge_id == room.challenge_id and not self._occupied(old.id):
                del self.rooms[old.id]
        self.rooms[room.id] = room
        return True

    def _presence(self, room_id: RoomId, user_id: UsuarioId) -> FakePresence | None:
        """A presença só vale enquanto dura a participação em que ela foi criada."""
        presence = self.present.get((room_id, user_id))
        room = self.rooms.get(room_id)
        if presence is None or room is None:
            return None
        for key, members in self.challenges.joined.items():
            joined_at = members.get(user_id)
            if key == room.challenge_id and joined_at is not None:
                return presence if joined_at <= presence.entered_at else None
        return None

    def _occupied(self, room_id: RoomId) -> bool:
        """Sem presença de participante a sessão não está aberta."""
        return any(
            key == room_id and self._presence(key, user_id) is not None
            for key, user_id in self.present
        )

    async def enter(self, room: Room, user_id: UsuarioId, mode: Mode, now: datetime) -> bool:
        current = self._presence(room.id, user_id)
        if current is not None:
            self.present[room.id, user_id] = replace(current, mode=mode)
            return False
        self.present[room.id, user_id] = FakePresence(mode, now)
        return True

    async def leave(self, room_id: RoomId, user_id: UsuarioId) -> bool:
        presence = self._presence(room_id, user_id)
        if presence is None or presence.answer is not None:
            return False
        del self.present[room_id, user_id]
        if not await self.presences(room_id):
            del self.rooms[room_id]
        return True

    async def presences(self, room_id: RoomId) -> list[Presence]:
        found = [
            Presence(user_id, self.challenges.people[user_id].nickname, p.mode, p.entered_at)
            for (key, user_id) in self.present
            if key == room_id and (p := self._presence(key, user_id)) is not None
        ]
        return sorted(found, key=lambda p: (p.entered_at, str(p.user_id)))

    async def attended(self, room_id: RoomId, user_id: UsuarioId) -> AttendedRoom | None:
        presence = self._presence(room_id, user_id)
        if presence is None:
            return None
        return AttendedRoom(self.rooms[room_id], presence.mode, presence.answer)

    async def unanswered(
        self, user_id: UsuarioId, challenge_id: UUID, now: datetime, since: datetime
    ) -> list[AttendedRoom]:
        found = [
            attended
            for room in self.rooms.values()
            if room.challenge_id == challenge_id and since <= room.ends_at <= now
            if (attended := await self.attended(room.id, user_id)) is not None
            and attended.answer is None
        ]
        return sorted(found, key=lambda a: a.room.ends_at, reverse=True)

    async def answer(
        self, room_id: RoomId, user_id: UsuarioId, answer: Answer, now: datetime
    ) -> bool:
        presence = self._presence(room_id, user_id)
        if presence is None or presence.answer is not None:
            return False
        self.present[room_id, user_id] = replace(presence, answer=answer)
        return True

    async def keep_day(self, user_id: UsuarioId, day: date) -> None:
        self.challenges.kept_days.setdefault(user_id, set()).add(day)

    async def has_mark(self, challenge_id: UUID, user_id: UsuarioId, day: date) -> bool:
        key = (challenge_id, user_id, day)
        return any((m.challenge_id, m.user_id, m.day) == key for m in self.challenges.marks)


@dataclass
class FakeNoticeRepository(NoticeRepository):
    """``due`` são os candidatos que o teste monta; desligado não é candidato."""

    on: set[UsuarioId] = field(default_factory=set)
    due: list[NoticeCandidate] = field(default_factory=list)
    sent: set[tuple[UsuarioId, date]] = field(default_factory=set)

    async def is_on(self, user_id: UsuarioId) -> bool:
        return user_id in self.on

    async def turn_on(self, user_id: UsuarioId, now: datetime) -> None:
        self.on.add(user_id)

    async def turn_off(self, user_id: UsuarioId) -> None:
        self.on.discard(user_id)

    async def candidates(self, now: datetime) -> list[NoticeCandidate]:
        return [c for c in self.due if c.user_id in self.on and c.room.ends_at > now]

    async def claim(self, user_id: UsuarioId, day: date, now: datetime) -> bool:
        if (user_id, day) in self.sent:
            return False
        self.sent.add((user_id, day))
        return True

    async def purge(self, before: date) -> int:
        old = {item for item in self.sent if item[1] < before}
        self.sent -= old
        return len(old)
