"""Ver, abrir ou entrar na sessão e responder. Sem commit.

Quem trava pessoa e desafio trava nesta ordem.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Final
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from tehia.modulos.salas.dominio.room import (
    SESSION_LENGTH,
    Answer,
    Mode,
    Room,
    RoomId,
    answer_deadline,
    is_open,
    is_running,
    session_day,
)
from tehia.modulos.salas.providers.repository import (
    AttendedRoom,
    Membership,
    RoomRepository,
)
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

PENDING_WINDOW: Final = timedelta(days=3)
"""Quanto para trás ``unanswered`` procura; o prazo exato é ``answer_deadline``."""


@dataclass(frozen=True, slots=True)
class RoomPerson:
    nickname: str
    mode: Mode
    is_me: bool


@dataclass(frozen=True, slots=True)
class LiveRoom:
    id: RoomId
    ends_at: datetime
    people: list[RoomPerson]
    """Só quem entrou e continua no desafio, em ordem de entrada."""
    am_in: bool


@dataclass(frozen=True, slots=True)
class PendingQuestion:
    """A pergunta final da própria pessoa."""

    session_id: RoomId
    ended_at: datetime
    mode: Mode
    answer_until: datetime


@dataclass(frozen=True, slots=True)
class RoomView:
    topic: Topic
    running: bool
    """Desafio liberado e em andamento: dá para abrir ou entrar."""
    server_now: datetime
    """Para o portal corrigir o relógio do aparelho."""
    room: LiveRoom | None
    """Com ``running`` falso, só aparece para quem já está nela."""
    pending: PendingQuestion | None
    """A sessão encerrada mais recente, sem resposta e dentro do prazo."""


class EnterStatus(StrEnum):
    ENTERED = "entrou"
    ALREADY_IN = "ja_esta"
    NOT_RUNNING = "desafio_fora_de_andamento"
    NOT_FOUND = "nao_encontrado"


class AnswerStatus(StrEnum):
    SAVED = "ok"
    UNCHANGED = "igual"
    TOO_EARLY = "sessao_em_andamento"
    TOO_LATE = "prazo_encerrado"
    ALREADY_ANSWERED = "ja_respondida"
    NOT_FOUND = "nao_encontrado"


@dataclass(frozen=True, slots=True)
class AnswerResult:
    status: AnswerStatus
    mark_day: date | None = None
    """Preenchido quando cabe oferecer "Marcar o dia": sessão do assunto, dia ainda sem
    marcação e marcável (hoje ou ontem, no período e desde a entrada)."""


class RoomService:
    def __init__(self, repository: RoomRepository) -> None:
        self._repository = repository

    async def view(
        self, user_id: UsuarioId, timezone: str, challenge_id: UUID, now: datetime
    ) -> RoomView | None:
        """``None`` para desafio inexistente ou alheio, sem distinção."""
        membership = await self._repository.membership(user_id, challenge_id)
        if membership is None:
            return None
        return await self._view(user_id, timezone, membership, now)

    async def live(self, user_id: UsuarioId, challenge_id: UUID, now: datetime) -> LiveRoom | None:
        """A sessão de agora, como a tela do desafio a mostra; ``None`` para quem não participa."""
        membership = await self._repository.membership(user_id, challenge_id)
        if membership is None:
            return None
        running = is_running(membership.challenge, now)
        return await self._live_room(user_id, challenge_id, running, now)

    async def enter(
        self,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: UUID,
        mode: Mode,
        now: datetime,
    ) -> tuple[EnterStatus, RoomView | None]:
        """Entra na sessão aberta do desafio ou abre uma. A vista é ``None`` nas recusas."""
        await self._repository.lock_user(user_id)
        membership = await self._repository.membership(user_id, challenge_id, lock=True)
        if membership is None:
            return EnterStatus.NOT_FOUND, None
        if not is_running(membership.challenge, now):
            return EnterStatus.NOT_RUNNING, None
        room = await self._open_room(challenge_id, now)
        first = await self._repository.enter(room, user_id, mode, now)
        status = EnterStatus.ENTERED if first else EnterStatus.ALREADY_IN
        return status, await self._view(user_id, timezone, membership, now)

    async def leave(self, user_id: UsuarioId, session_id: RoomId, now: datetime) -> bool:
        """Sai da sessão ainda aberta; ``False`` se não está nela ou ela já terminou.

        Quem sai some da lista e não recebe a pergunta final. Pode entrar de novo.
        """
        await self._repository.lock_user(user_id)
        attended = await self._repository.attended(session_id, user_id)
        if attended is None:
            return False
        challenge_id = attended.room.challenge_id
        if await self._repository.membership(user_id, challenge_id, lock=True) is None:
            return False
        if not is_open(attended.room, now):
            return False
        return await self._repository.leave(session_id, user_id)

    async def answer(
        self,
        user_id: UsuarioId,
        timezone: str,
        session_id: RoomId,
        answer: Answer,
        now: datetime,
    ) -> AnswerResult:
        """Só de ``ends_at`` até ``answer_deadline``; "Fiz" guarda ``session_day``.

        Nunca marca ponto. ``NOT_FOUND``: não esteve na sessão (ou já saiu do desafio).
        """
        await self._repository.lock_user(user_id)
        attended = await self._repository.attended(session_id, user_id)
        if attended is None:
            return AnswerResult(AnswerStatus.NOT_FOUND)
        # A trava do desafio faz fila com a saída, que apaga a presença.
        challenge_id = attended.room.challenge_id
        membership = await self._repository.membership(user_id, challenge_id, lock=True)
        if membership is None:
            return AnswerResult(AnswerStatus.NOT_FOUND)
        room = attended.room
        if now < room.ends_at:
            return AnswerResult(AnswerStatus.TOO_EARLY)
        if attended.answer is not None:
            if attended.answer is not answer:
                return AnswerResult(AnswerStatus.ALREADY_ANSWERED)
            status = AnswerStatus.UNCHANGED
        else:
            if now >= answer_deadline(room, timezone):
                return AnswerResult(AnswerStatus.TOO_LATE)
            if not await self._repository.answer(session_id, user_id, answer, now):
                return AnswerResult(AnswerStatus.ALREADY_ANSWERED)
            if answer is Answer.DONE:
                await self._repository.keep_day(user_id, session_day(room, timezone))
            status = AnswerStatus.SAVED
        mark_day = await self._mark_day(user_id, timezone, membership, attended, now)
        return AnswerResult(status, mark_day)

    async def _open_room(self, challenge_id: UUID, now: datetime) -> Room:
        """A sessão vigente do desafio, abrindo uma se não houver."""
        current = await self._repository.current_room(challenge_id, now)
        if current is not None:
            return current
        room = Room(RoomId(uuid4()), challenge_id, now, now + SESSION_LENGTH)
        if await self._repository.create_room(room, now):
            return room
        current = await self._repository.current_room(challenge_id, now)
        if current is None:
            raise RuntimeError("sessão recusada sem outra aberta no desafio")
        return current

    async def _view(
        self, user_id: UsuarioId, timezone: str, membership: Membership, now: datetime
    ) -> RoomView:
        challenge = membership.challenge
        running = is_running(challenge, now)
        return RoomView(
            topic=challenge.topic,
            running=running,
            server_now=now,
            room=await self._live_room(user_id, challenge.id, running, now),
            pending=await self._pending(user_id, timezone, challenge.id, now),
        )

    async def _live_room(
        self, user_id: UsuarioId, challenge_id: UUID, running: bool, now: datetime
    ) -> LiveRoom | None:
        room = await self._repository.current_room(challenge_id, now)
        if room is None:
            return None
        presences = await self._repository.presences(room.id)
        people = [RoomPerson(p.nickname, p.mode, p.user_id == user_id) for p in presences]
        am_in = any(person.is_me for person in people)
        # Sessão esvaziada pela saída do desafio não se mostra: não há ninguém lá.
        if not people or not (running or am_in):
            return None
        return LiveRoom(room.id, room.ends_at, people, am_in)

    async def _pending(
        self, user_id: UsuarioId, timezone: str, challenge_id: UUID, now: datetime
    ) -> PendingQuestion | None:
        found = await self._repository.unanswered(
            user_id, challenge_id, now, since=now - PENDING_WINDOW
        )
        for attended in found:
            deadline = answer_deadline(attended.room, timezone)
            if now < deadline:
                return PendingQuestion(
                    attended.room.id, attended.room.ends_at, attended.mode, deadline
                )
        return None

    async def _mark_day(
        self,
        user_id: UsuarioId,
        timezone: str,
        membership: Membership,
        attended: AttendedRoom,
        now: datetime,
    ) -> date | None:
        """O dia a oferecer em "Marcar o dia"; mesmas condições da marcação nos desafios."""
        if attended.mode is not Mode.TOPIC:
            return None
        zone = ZoneInfo(timezone)
        challenge = membership.challenge
        day = session_day(attended.room, timezone)
        today = now.astimezone(zone).date()
        first = max(challenge.starts_on, membership.joined_at.astimezone(zone).date())
        last = challenge.starts_on + timedelta(days=challenge.duration - 1)
        if (today - day).days not in (0, 1) or not first <= day <= last:
            return None
        if await self._repository.has_mark(challenge.id, user_id, day):
            return None
        return day
