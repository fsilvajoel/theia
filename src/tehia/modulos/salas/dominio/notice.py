"""Regras do aviso "me avise quando alguém começar" e do link que o desliga. Sem I/O."""

import base64
import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Final
from uuid import UUID
from zoneinfo import ZoneInfo

from tehia.modulos.salas.dominio.room import Room, RoomChallenge
from tehia.shared.ids import UsuarioId

NOTICE_FROM: Final = time(9)
NOTICE_UNTIL: Final = time(21)
"""Exclusivo: às 21:00 em ponto já não sai."""
MIN_REMAINING: Final = timedelta(minutes=5)


@dataclass(frozen=True, slots=True)
class NoticeCandidate:
    """Participante com o aviso ligado, fora de uma sessão vigente que tem gente."""

    user_id: UsuarioId
    email: str
    timezone: str
    challenge: RoomChallenge
    room: Room


@dataclass(frozen=True, slots=True)
class OutgoingNotice:
    to: str
    subject: str
    body: str


def may_notify(candidate: NoticeCandidate, now: datetime) -> bool:
    """Das 9h às 21h no fuso da pessoa, desafio em andamento e 5 minutos ou mais pela frente."""
    local = now.astimezone(ZoneInfo(candidate.timezone))
    if not NOTICE_FROM <= local.time() < NOTICE_UNTIL:
        return False
    challenge = candidate.challenge
    today = now.astimezone(ZoneInfo(challenge.timezone)).date()
    return (
        challenge.released
        and 0 <= (today - challenge.starts_on).days < challenge.duration
        and candidate.room.ends_at - now >= MIN_REMAINING
    )


def unsubscribe_token(secret: str, user_id: UsuarioId) -> str:
    """``{user_id.hex}.{HMAC-SHA256 de "aviso:{user_id}" em base64 url sem "="}``; não vence."""
    digest = hmac.digest(secret.encode(), f"aviso:{user_id}".encode(), hashlib.sha256)
    return f"{user_id.hex}.{base64.urlsafe_b64encode(digest).decode().rstrip('=')}"


def read_unsubscribe_token(secret: str, token: str) -> UsuarioId | None:
    """``None`` para token malformado ou com assinatura errada; comparação em tempo constante."""
    if not token.isascii():
        return None
    try:
        user_id = UsuarioId(UUID(hex=token.partition(".")[0]))
    except ValueError:
        return None
    # Compara o token inteiro: só a forma canônica vale.
    expected = unsubscribe_token(secret, user_id)
    return user_id if hmac.compare_digest(token, expected) else None
