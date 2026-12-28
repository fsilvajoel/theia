"""Ver, abrir ou entrar na sessão e responder. Sem commit.

Quem trava pessoa e desafio trava nesta ordem.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Final
from uuid import UUID

from tehia.modulos.salas.dominio.room import Answer, Mode, RoomId
from tehia.modulos.salas.providers.repository import RoomRepository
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
        raise NotImplementedError

    async def enter(
        self,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: UUID,
        mode: Mode,
        now: datetime,
    ) -> tuple[EnterStatus, RoomView | None]:
        """Entra na sessão aberta do desafio ou abre uma. A vista é ``None`` nas recusas."""
        raise NotImplementedError

    async def leave(self, user_id: UsuarioId, session_id: RoomId, now: datetime) -> bool:
        """Sai da sessão ainda aberta; ``False`` se não está nela ou ela já terminou.

        Quem sai some da lista e não recebe a pergunta final. Pode entrar de novo.
        """
        raise NotImplementedError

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
        raise NotImplementedError
