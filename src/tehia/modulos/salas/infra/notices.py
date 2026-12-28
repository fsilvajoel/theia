"""SQL do aviso de sessão."""

from datetime import date, datetime
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.salas.dominio.notice import NoticeCandidate
from tehia.modulos.salas.dominio.room import Room, RoomChallenge, RoomId
from tehia.modulos.salas.providers.repository import NoticeRepository
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

_CANDIDATES: Final = """
SELECT l.usuario_id, a.email, u.fuso, d.id AS desafio_id, d.assunto, d.inicio AS desafio_inicio,
       d.duracao, d.fuso AS desafio_fuso, s.id AS sessao_id, s.inicio, s.fim
FROM salas_avisos_ligados l
JOIN usuarios u ON u.id = l.usuario_id
JOIN (
    SELECT usuario_id, MIN(identificador) AS email
    FROM acessos WHERE tipo = 'email' GROUP BY usuario_id
) a ON a.usuario_id = l.usuario_id
JOIN participacoes p ON p.usuario_id = l.usuario_id
JOIN desafios d ON d.id = p.desafio_id AND d.liberado_em IS NOT NULL
JOIN salas_sessoes s ON s.desafio_id = d.id AND s.fim > :now
WHERE EXISTS (SELECT 1 FROM salas_presencas x WHERE x.sessao_id = s.id)
  AND NOT EXISTS (
      SELECT 1 FROM salas_presencas x
      WHERE x.sessao_id = s.id AND x.usuario_id = l.usuario_id
  )
ORDER BY l.usuario_id, s.inicio, s.id
"""

# ``SKIP LOCKED``: conta sendo apagada é pulada, sem esperar nem violar a chave estrangeira.
# O ``NOT EXISTS`` evita esperar quem está apagando o registro do dia.
_CLAIM: Final = """
INSERT INTO salas_avisos_enviados (usuario_id, dia, enviado_em)
SELECT u.id, :day, :now FROM usuarios u
WHERE u.id = :user_id
  AND NOT EXISTS (
      SELECT 1 FROM salas_avisos_enviados e WHERE e.usuario_id = u.id AND e.dia = :day
  )
FOR KEY SHARE OF u SKIP LOCKED
ON CONFLICT DO NOTHING
RETURNING usuario_id
"""


class SqlNoticeRepository(NoticeRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def is_on(self, user_id: UsuarioId) -> bool:
        found = await self._session.execute(
            text("SELECT 1 FROM salas_avisos_ligados WHERE usuario_id = :user_id"),
            {"user_id": user_id},
        )
        return found.first() is not None

    async def turn_on(self, user_id: UsuarioId, now: datetime) -> None:
        await self._session.execute(
            text(
                "INSERT INTO salas_avisos_ligados (usuario_id, ligado_em) "
                "VALUES (:user_id, :now) ON CONFLICT DO NOTHING"
            ),
            {"user_id": user_id, "now": now},
        )

    async def turn_off(self, user_id: UsuarioId) -> None:
        await self._session.execute(
            text("DELETE FROM salas_avisos_ligados WHERE usuario_id = :user_id"),
            {"user_id": user_id},
        )

    async def candidates(self, now: datetime) -> list[NoticeCandidate]:
        rows = await self._session.execute(text(_CANDIDATES), {"now": now})
        return [
            NoticeCandidate(
                user_id=UsuarioId(row.usuario_id),
                email=row.email,
                timezone=row.fuso,
                challenge=RoomChallenge(
                    id=row.desafio_id,
                    topic=Topic(row.assunto),
                    starts_on=row.desafio_inicio,
                    duration=row.duracao,
                    timezone=row.desafio_fuso,
                    released=True,
                ),
                room=Room(RoomId(row.sessao_id), row.desafio_id, row.inicio, row.fim),
            )
            for row in rows
        ]

    async def claim(self, user_id: UsuarioId, day: date, now: datetime) -> bool:
        claimed = await self._session.execute(
            text(_CLAIM), {"user_id": user_id, "day": day, "now": now}
        )
        return claimed.first() is not None

    async def purge(self, before: date) -> int:
        removed = await self._session.execute(
            text("DELETE FROM salas_avisos_enviados WHERE dia < :before RETURNING usuario_id"),
            {"before": before},
        )
        return len(removed.all())
