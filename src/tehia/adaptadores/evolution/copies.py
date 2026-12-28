"""Apaga mensagens direto no banco da Evolution (v2.3.8).

A API da Evolution não tem rota que apague só a cópia. ``MessageUpdate`` e ``Media``
saem em cascata com ``Message``. A mesma pessoa aparece como telefone
(``...@s.whatsapp.net``) e como ``...@lid``, em ``key.remoteJid`` ou ``key.remoteJidAlt``.
"""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from tehia.adaptadores.banco.url_migracao import url_para_alembic
from tehia.shared.portas.channel_copies import ChannelCopiesPort

_ALIASES = text(
    """
    SELECT DISTINCT alias.jid
    FROM "Message" AS m
    CROSS JOIN LATERAL (VALUES (m.key->>'remoteJid'), (m.key->>'remoteJidAlt')) AS alias(jid)
    WHERE (m.key->>'remoteJid' = :phone OR m.key->>'remoteJidAlt' = :phone)
      AND alias.jid <> ''
      AND alias.jid NOT LIKE '%@g.us'
      AND alias.jid NOT LIKE '%@broadcast'
    """
)

_ERASE_HOLDER = text(
    """
    DELETE FROM "Message"
    WHERE "messageTimestamp" <= :until
      AND (
        key->>'remoteJid' = ANY(:jids)
        OR key->>'remoteJidAlt' = ANY(:jids)
        OR key->>'participant' = ANY(:jids)
        OR key->>'participantAlt' = ANY(:jids)
      )
    """
)

# Cache de "tem WhatsApp?": também guarda o número.
_ERASE_HOLDER_CACHE = text(
    """
    DELETE FROM "IsOnWhatsapp"
    WHERE "remoteJid" = ANY(:jids)
       OR lid = ANY(:jids)
       OR string_to_array("jidOptions", ',') && CAST(:jids AS text[])
    """
)

_ERASE_OLDER = text('DELETE FROM "Message" WHERE "messageTimestamp" < :cutoff')


class EvolutionMessageCopies(ChannelCopiesPort):
    """Sem pool próprio: uma conexão curta por operação, poucas vezes por hora."""

    def __init__(self, database_url: str) -> None:
        self._engine = create_async_engine(
            url_para_alembic(database_url, None),
            poolclass=NullPool,
            hide_parameters=True,
            connect_args={"connect_timeout": 10},
        )

    async def erase_older_than(self, cutoff: datetime) -> int:
        async with self._engine.begin() as connection:
            result = await connection.execute(_ERASE_OLDER, {"cutoff": int(cutoff.timestamp())})
        return result.rowcount

    async def erase_holder(self, phone: str, until: datetime) -> int:
        async with self._engine.begin() as connection:
            found = await connection.execute(_ALIASES, {"phone": phone})
            jids = sorted({phone, *(str(jid) for jid in found.scalars())})
            result = await connection.execute(
                _ERASE_HOLDER, {"jids": jids, "until": int(until.timestamp())}
            )
            await connection.execute(_ERASE_HOLDER_CACHE, {"jids": jids})
        return result.rowcount
