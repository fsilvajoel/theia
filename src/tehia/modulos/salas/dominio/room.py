"""Sessão de 25 minutos, presença e resposta. Sem I/O."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from typing import Final, NewType
from uuid import UUID
from zoneinfo import ZoneInfo

from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

SESSION_LENGTH: Final = timedelta(minutes=25)

RoomId = NewType("RoomId", UUID)


class Mode(StrEnum):
    NEUTRAL = "neutro"
    """"Ana está focando"; é o padrão."""
    TOPIC = "assunto"
    """Frase pronta do assunto do desafio."""


class Answer(StrEnum):
    """Resposta particular: nunca aparece para outra pessoa."""

    DONE = "fiz"
    PROGRESS = "avancei"
    STUCK = "travei"


@dataclass(frozen=True, slots=True)
class RoomChallenge:
    """O que a sala sabe do desafio."""

    id: UUID
    topic: Topic
    starts_on: date
    duration: int
    timezone: str
    """Fuso de quem criou; rege o calendário do desafio."""
    released: bool


@dataclass(frozen=True, slots=True)
class Room:
    id: RoomId
    challenge_id: UUID
    starts_at: datetime
    ends_at: datetime
    """``starts_at`` mais ``SESSION_LENGTH``: todos terminam juntos."""


@dataclass(frozen=True, slots=True)
class Presence:
    user_id: UsuarioId
    nickname: str
    mode: Mode
    entered_at: datetime


def is_running(challenge: RoomChallenge, now: datetime) -> bool:
    """Liberado e, no fuso do desafio, entre o primeiro e o último dia (inclusive)."""
    today = now.astimezone(ZoneInfo(challenge.timezone)).date()
    elapsed = (today - challenge.starts_on).days
    return challenge.released and 0 <= elapsed < challenge.duration


def is_open(room: Room, now: datetime) -> bool:
    """``starts_at <= now < ends_at``."""
    return room.starts_at <= now < room.ends_at


def session_day(room: Room, timezone: str) -> date:
    """Data de ``starts_at`` no fuso da pessoa: é o dia que o "Fiz" guarda."""
    return room.starts_at.astimezone(ZoneInfo(timezone)).date()


def answer_deadline(room: Room, timezone: str) -> datetime:
    """Instante (exclusivo) em que acaba o dia seguinte ao de ``ends_at``, no fuso da pessoa."""
    zone = ZoneInfo(timezone)
    after_next = room.ends_at.astimezone(zone).date() + timedelta(days=2)
    return datetime.combine(after_next, time(), zone).astimezone(UTC)
