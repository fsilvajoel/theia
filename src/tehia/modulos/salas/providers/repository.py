"""Portas de persistência das salas e do aviso. Nada aqui lê tarefas."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol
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
from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class Membership:
    challenge: RoomChallenge
    joined_at: datetime


@dataclass(frozen=True, slots=True)
class AttendedRoom:
    """Uma sessão em que a pessoa esteve, com a presença dela."""

    room: Room
    mode: Mode
    answer: Answer | None
    """Só a da própria pessoa."""


class RoomRepository(Protocol):
    async def lock_user(self, user_id: UsuarioId) -> None:
        """Mesma fila por pessoa dos desafios, até o fim da transação."""
        ...

    async def membership(
        self, user_id: UsuarioId, challenge_id: UUID, *, lock: bool = False
    ) -> Membership | None:
        """``None`` se não participa ou o desafio não existe.

        ``lock`` trava a linha do desafio; chame depois de ``lock_user``.
        """
        ...

    async def current_room(self, challenge_id: UUID, now: datetime) -> Room | None:
        """A sessão do desafio com ``ends_at > now``."""
        ...

    async def create_room(self, room: Room, now: datetime) -> bool:
        """Encerra a vencida e grava esta; ``False`` se já há outra aberta no desafio."""
        ...

    async def enter(self, room: Room, user_id: UsuarioId, mode: Mode, now: datetime) -> bool:
        """``True`` na primeira vez; repetir só troca o modo. A pessoa precisa participar."""
        ...

    async def leave(self, room_id: RoomId, user_id: UsuarioId) -> bool:
        """Apaga a presença sem resposta; ``False`` se não havia.

        Sessão que ficou vazia é apagada: quem chegar depois abre outra, de 25 minutos.
        """
        ...

    async def presences(self, room_id: RoomId) -> list[Presence]:
        """Em ordem de entrada. Quem saiu do desafio não aparece."""
        ...

    async def attended(self, room_id: RoomId, user_id: UsuarioId) -> AttendedRoom | None:
        """``None`` se a sessão não existe ou a pessoa não esteve nela."""
        ...

    async def unanswered(
        self, user_id: UsuarioId, challenge_id: UUID, now: datetime, since: datetime
    ) -> list[AttendedRoom]:
        """Sessões dela com ``since <= ends_at <= now`` e sem resposta, da mais recente."""
        ...

    async def answer(
        self, room_id: RoomId, user_id: UsuarioId, answer: Answer, now: datetime
    ) -> bool:
        """Grava só se ainda não havia resposta; ``False`` caso contrário."""
        ...

    async def keep_day(self, user_id: UsuarioId, day: date) -> None:
        """Grava em ``dias_guardados`` (dia ativo); repetir não duplica."""
        ...

    async def has_mark(self, challenge_id: UUID, user_id: UsuarioId, day: date) -> bool:
        """A pessoa já marcou ``day`` no desafio."""
        ...


class NoticeRepository(Protocol):
    async def is_on(self, user_id: UsuarioId) -> bool: ...

    async def turn_on(self, user_id: UsuarioId, now: datetime) -> None:
        """Repetir não duplica nem muda ``ligado_em``."""
        ...

    async def turn_off(self, user_id: UsuarioId) -> None:
        """Sem efeito se já desligado ou se a conta não existe."""
        ...

    async def candidates(self, now: datetime) -> list[NoticeCandidate]:
        """Aviso ligado, com e-mail, participante de desafio liberado com sessão vigente
        (``ends_at > now``) que tem ao menos uma presença, e a própria pessoa fora dela.
        Um item por pessoa e sessão.
        """
        ...

    async def claim(self, user_id: UsuarioId, day: date, now: datetime) -> bool:
        """``True`` só na primeira vez no ``day``; quem recebe ``True`` envia."""
        ...

    async def purge(self, before: date) -> int:
        """Apaga os registros de aviso com ``dia < before``; devolve quantos."""
        ...
