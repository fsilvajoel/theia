"""Candidato a aviso para os testes: desafio de leitura de 27/12/2026 a 02/01/2027."""

from datetime import UTC, date, datetime, timedelta
from typing import Final
from uuid import uuid4

from tehia.modulos.salas.dominio.notice import NoticeCandidate
from tehia.modulos.salas.dominio.room import Room, RoomChallenge, RoomId
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

ZONE: Final = "America/Sao_Paulo"
# 10:00 em São Paulo.
NOW: Final = datetime(2026, 12, 28, 13, tzinfo=UTC)


def candidate(
    now: datetime = NOW,
    *,
    remaining: timedelta = timedelta(minutes=20),
    timezone: str = ZONE,
    topic: Topic = Topic.READING,
    released: bool = True,
    user_id: UsuarioId | None = None,
    email: str = "leo@exemplo.com",
) -> NoticeCandidate:
    challenge = RoomChallenge(
        id=uuid4(),
        topic=topic,
        starts_on=date(2026, 12, 27),
        duration=7,
        timezone=ZONE,
        released=released,
    )
    ends_at = now + remaining
    room = Room(RoomId(uuid4()), challenge.id, ends_at - timedelta(minutes=25), ends_at)
    return NoticeCandidate(user_id or UsuarioId(uuid4()), email, timezone, challenge, room)
