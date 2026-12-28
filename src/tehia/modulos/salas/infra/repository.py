"""SQL das salas. Não consulta ``tarefas``, ``pontos_eventos`` nem ``dias``.

Ordem de travas: conta (quem chama) -> pessoa -> desafio -> sessão e presença. Nenhuma tabela
das salas aponta para ``usuarios``: quem segura o desafio nunca fica esperando uma conta.
"""

from datetime import date, datetime
from typing import Final
from uuid import UUID

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.salas.dominio.room import (
    Answer,
    Mode,
    Presence,
    Room,
    RoomChallenge,
    RoomId,
)
from tehia.modulos.salas.providers.repository import AttendedRoom, Membership, RoomRepository
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

_LOCK_CHALLENGE: Final = text("SELECT id FROM desafios WHERE id = :challenge FOR UPDATE")

_LOCK_ROOM_CHALLENGE: Final = text(
    "SELECT id FROM desafios WHERE id = "
    "(SELECT desafio_id FROM salas_sessoes WHERE id = :room) FOR UPDATE"
)

_MEMBERSHIP: Final = text(
    """
    SELECT d.id, d.assunto, d.inicio, d.duracao, d.fuso, d.liberado_em, p.entrou_em
      FROM desafios d
      JOIN participacoes p ON p.desafio_id = d.id
     WHERE d.id = :challenge AND p.usuario_id = :user
    """
)

# Sessão sem presença não está aberta: quem estava saiu do desafio e a cascata levou só a presença.
_CURRENT_ROOM: Final = text(
    """
    SELECT s.id, s.desafio_id, s.inicio, s.fim FROM salas_sessoes s
     WHERE s.desafio_id = :challenge AND s.fim > :now
       AND EXISTS (SELECT 1 FROM salas_presencas p WHERE p.sessao_id = s.id)
     ORDER BY s.inicio DESC
     LIMIT 1
    """
)

_DELETE_EMPTY_ROOMS: Final = text(
    "DELETE FROM salas_sessoes s WHERE s.desafio_id = :challenge "
    "AND NOT EXISTS (SELECT 1 FROM salas_presencas p WHERE p.sessao_id = s.id)"
)

# A presença some em cascata com a participação: o que está na tabela é de quem participa.
_PRESENCES: Final = text(
    """
    SELECT p.usuario_id, COALESCE(a.apelido, '') AS apelido, p.modo, p.entrou_em
      FROM salas_presencas p
      LEFT JOIN apelidos a ON a.usuario_id = p.usuario_id
     WHERE p.sessao_id = :room
     ORDER BY p.entrou_em, p.usuario_id
    """
)

_ATTENDED: Final = (
    "SELECT s.id, s.desafio_id, s.inicio, s.fim, p.modo, p.resposta "
    "FROM salas_presencas p JOIN salas_sessoes s ON s.id = p.sessao_id "
    "WHERE p.usuario_id = :user "
)


def _room(row: RowMapping) -> Room:
    return Room(RoomId(row["id"]), row["desafio_id"], row["inicio"], row["fim"])


def _attended(row: RowMapping) -> AttendedRoom:
    answer = None if row["resposta"] is None else Answer(row["resposta"])
    return AttendedRoom(_room(row), Mode(row["modo"]), answer)


class SqlRoomRepository(RoomRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_user(self, user_id: UsuarioId) -> None:
        """A mesma chave dos desafios, para as duas filas serem uma só."""
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"desafios:{user_id}"}
        )

    async def membership(
        self, user_id: UsuarioId, challenge_id: UUID, *, lock: bool = False
    ) -> Membership | None:
        # A trava vai em comando separado: num FOR UPDATE com JOIN, quem esperou ainda veria
        # a participação apagada por quem segurava o desafio.
        if lock:
            await self._session.execute(_LOCK_CHALLENGE, {"challenge": challenge_id})
        result = await self._session.execute(
            _MEMBERSHIP, {"challenge": challenge_id, "user": user_id}
        )
        row = result.mappings().one_or_none()
        if row is None:
            return None
        challenge = RoomChallenge(
            id=row["id"],
            topic=Topic(row["assunto"]),
            starts_on=row["inicio"],
            duration=row["duracao"],
            timezone=row["fuso"],
            released=row["liberado_em"] is not None,
        )
        return Membership(challenge, row["entrou_em"])

    async def current_room(self, challenge_id: UUID, now: datetime) -> Room | None:
        result = await self._session.execute(_CURRENT_ROOM, {"challenge": challenge_id, "now": now})
        row = result.mappings().one_or_none()
        return None if row is None else _room(row)

    async def create_room(self, room: Room, now: datetime) -> bool:
        """A nova fica vazia até o ``enter``, na mesma transação e sob a trava do desafio."""
        await self._session.execute(_LOCK_CHALLENGE, {"challenge": room.challenge_id})
        await self._session.execute(_DELETE_EMPTY_ROOMS, {"challenge": room.challenge_id})
        await self._session.execute(
            text(
                "UPDATE salas_sessoes SET vigente = FALSE "
                "WHERE desafio_id = :challenge AND vigente AND fim <= :now"
            ),
            {"challenge": room.challenge_id, "now": now},
        )
        result = await self._session.execute(
            text(
                "INSERT INTO salas_sessoes (id, desafio_id, inicio, fim) "
                "VALUES (:id, :challenge, :starts_at, :ends_at) "
                "ON CONFLICT DO NOTHING RETURNING id"
            ),
            {
                "id": room.id,
                "challenge": room.challenge_id,
                "starts_at": room.starts_at,
                "ends_at": room.ends_at,
            },
        )
        return result.scalar_one_or_none() is not None

    async def enter(self, room: Room, user_id: UsuarioId, mode: Mode, now: datetime) -> bool:
        params = {
            "room": room.id,
            "challenge": room.challenge_id,
            "user": user_id,
            "mode": mode.value,
            "now": now,
        }
        result = await self._session.execute(
            text(
                "INSERT INTO salas_presencas "
                "(sessao_id, desafio_id, usuario_id, modo, entrou_em) "
                "VALUES (:room, :challenge, :user, :mode, :now) "
                "ON CONFLICT (sessao_id, usuario_id) DO NOTHING RETURNING usuario_id"
            ),
            params,
        )
        if result.scalar_one_or_none() is not None:
            return True
        await self._session.execute(
            text(
                "UPDATE salas_presencas SET modo = :mode "
                "WHERE sessao_id = :room AND usuario_id = :user"
            ),
            params,
        )
        return False

    async def leave(self, room_id: RoomId, user_id: UsuarioId) -> bool:
        # Com o desafio travado, ninguém entra numa sessão que está sendo apagada e duas
        # saídas juntas não deixam sessão vazia.
        await self._session.execute(_LOCK_ROOM_CHALLENGE, {"room": room_id})
        result = await self._session.execute(
            text(
                "DELETE FROM salas_presencas WHERE sessao_id = :room AND usuario_id = :user "
                "AND resposta IS NULL RETURNING usuario_id"
            ),
            {"room": room_id, "user": user_id},
        )
        if result.scalar_one_or_none() is None:
            return False
        await self._session.execute(
            text(
                "DELETE FROM salas_sessoes s WHERE s.id = :room AND NOT EXISTS "
                "(SELECT 1 FROM salas_presencas p WHERE p.sessao_id = s.id)"
            ),
            {"room": room_id},
        )
        return True

    async def presences(self, room_id: RoomId) -> list[Presence]:
        result = await self._session.execute(_PRESENCES, {"room": room_id})
        return [
            Presence(
                UsuarioId(row["usuario_id"]), row["apelido"], Mode(row["modo"]), row["entrou_em"]
            )
            for row in result.mappings()
        ]

    async def attended(self, room_id: RoomId, user_id: UsuarioId) -> AttendedRoom | None:
        result = await self._session.execute(
            text(_ATTENDED + "AND p.sessao_id = :room"), {"room": room_id, "user": user_id}
        )
        row = result.mappings().one_or_none()
        return None if row is None else _attended(row)

    async def unanswered(
        self, user_id: UsuarioId, challenge_id: UUID, now: datetime, since: datetime
    ) -> list[AttendedRoom]:
        result = await self._session.execute(
            text(
                _ATTENDED + "AND p.desafio_id = :challenge AND p.resposta IS NULL "
                "AND s.fim >= :since AND s.fim <= :now ORDER BY s.fim DESC"
            ),
            {"user": user_id, "challenge": challenge_id, "now": now, "since": since},
        )
        return [_attended(row) for row in result.mappings()]

    async def answer(
        self, room_id: RoomId, user_id: UsuarioId, answer: Answer, now: datetime
    ) -> bool:
        # Desafio antes da presença: quem remove a pessoa grava o dia e depois apaga a
        # presença, a ordem inversa de responder e guardar o dia.
        await self._session.execute(_LOCK_ROOM_CHALLENGE, {"room": room_id})
        result = await self._session.execute(
            text(
                "UPDATE salas_presencas SET resposta = :answer, respondida_em = :now "
                "WHERE sessao_id = :room AND usuario_id = :user AND resposta IS NULL "
                "RETURNING usuario_id"
            ),
            {"room": room_id, "user": user_id, "answer": answer.value, "now": now},
        )
        return result.scalar_one_or_none() is not None

    async def keep_day(self, user_id: UsuarioId, day: date) -> None:
        await self._session.execute(
            text(
                "INSERT INTO dias_guardados (usuario_id, dia) VALUES (:user, :day) "
                "ON CONFLICT DO NOTHING"
            ),
            {"user": user_id, "day": day},
        )

    async def has_mark(self, challenge_id: UUID, user_id: UsuarioId, day: date) -> bool:
        result = await self._session.execute(
            text(
                "SELECT 1 FROM marcacoes "
                "WHERE desafio_id = :challenge AND usuario_id = :user AND dia = :day"
            ),
            {"challenge": challenge_id, "user": user_id, "day": day},
        )
        return result.scalar_one_or_none() is not None
