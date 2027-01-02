"""SQL dos códigos de ligação (``whatsapp_link_codes`` e ``whatsapp_link_attempts``)."""

from datetime import datetime
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.contas.dominio.whatsapp_link import (
    AccountFacts,
    LinkState,
    PendingLink,
    phone_suffix,
)
from tehia.modulos.contas.providers.whatsapp_link import WhatsappLinkRepository
from tehia.shared.ids import UsuarioId

_SELECT_PENDING: Final = (
    "SELECT user_id, state, phone_user_id, expires_at FROM whatsapp_link_codes "
    "WHERE user_id = :user AND expires_at > :now"
)
_AWAITING_PHONE: Final = (
    "WHERE phone_user_id = :phone AND state = 'waiting_phone' AND expires_at > :now "
    "RETURNING user_id"
)


class SqlWhatsappLinkRepository(WhatsappLinkRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def account(self, user_id: UsuarioId) -> AccountFacts | None:
        result = await self._session.execute(
            text(
                "SELECT u.consentiu_em IS NOT NULL "
                "AND u.status IN ('ativo', 'pausado') AS registered, u.telefone AS phone, "
                "EXISTS (SELECT 1 FROM acessos a WHERE a.usuario_id = u.id "
                "AND a.tipo = 'email') AS has_web_access "
                "FROM usuarios u WHERE u.id = :user"
            ),
            {"user": user_id},
        )
        row = result.mappings().one_or_none()
        if row is None:
            return None
        phone: str | None = row["phone"]
        return AccountFacts(
            registered=row["registered"],
            phone_suffix=None if phone is None else phone_suffix(phone),
            has_web_access=row["has_web_access"],
        )

    async def lock_sender(self, phone_user_id: UsuarioId) -> bool:
        result = await self._session.execute(
            text("SELECT 1 FROM usuarios WHERE id = :user FOR KEY SHARE"),
            {"user": phone_user_id},
        )
        return result.first() is not None

    async def save_code(self, user_id: UsuarioId, code_digest: str, expires_at: datetime) -> bool:
        result = await self._session.execute(
            text(
                "INSERT INTO whatsapp_link_codes (user_id, code_digest, expires_at) "
                "SELECT CAST(:user AS UUID), CAST(:digest AS TEXT), "
                "CAST(:expires AS TIMESTAMPTZ) WHERE NOT EXISTS ("
                "SELECT 1 FROM whatsapp_link_codes "
                "WHERE code_digest = :digest AND user_id <> :user) "
                "ON CONFLICT (user_id) DO UPDATE SET code_digest = EXCLUDED.code_digest, "
                "state = 'waiting_code', phone_user_id = NULL, "
                "expires_at = EXCLUDED.expires_at RETURNING user_id"
            ),
            {"user": user_id, "digest": code_digest, "expires": expires_at},
        )
        return result.first() is not None

    async def find(
        self, user_id: UsuarioId, now: datetime, *, lock: bool = False
    ) -> PendingLink | None:
        suffix = " FOR UPDATE" if lock else ""
        result = await self._session.execute(
            text(_SELECT_PENDING + suffix), {"user": user_id, "now": now}
        )
        row = result.mappings().one_or_none()
        if row is None:
            return None
        phone_user_id = row["phone_user_id"]
        return PendingLink(
            UsuarioId(row["user_id"]),
            LinkState(row["state"]),
            None if phone_user_id is None else UsuarioId(phone_user_id),
            row["expires_at"],
        )

    async def claim(
        self, code_digest: str, phone_user_id: UsuarioId, now: datetime
    ) -> UsuarioId | None:
        # A trava da linha faz o segundo remetente reler o estado e não achar nada.
        found = await self._session.execute(
            text(
                "SELECT user_id FROM whatsapp_link_codes WHERE code_digest = :digest "
                "AND state = 'waiting_code' AND expires_at > :now FOR UPDATE"
            ),
            {"digest": code_digest, "now": now},
        )
        user_id = found.scalar_one_or_none()
        if user_id is None:
            return None
        await self._session.execute(
            text("DELETE FROM whatsapp_link_codes WHERE phone_user_id = :phone"),
            {"phone": phone_user_id},
        )
        await self._session.execute(
            text(
                "UPDATE whatsapp_link_codes SET state = 'waiting_phone', "
                "phone_user_id = :phone WHERE user_id = :user"
            ),
            {"phone": phone_user_id, "user": user_id},
        )
        return UsuarioId(user_id)

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        statement = (
            "UPDATE whatsapp_link_codes SET state = 'waiting_web' "
            if accept
            else "DELETE FROM whatsapp_link_codes "
        )
        result = await self._session.execute(
            text(statement + _AWAITING_PHONE), {"phone": phone_user_id, "now": now}
        )
        return result.first() is not None

    async def claimed_by(self, phone_user_id: UsuarioId, now: datetime) -> bool:
        result = await self._session.execute(
            text(
                "SELECT 1 FROM whatsapp_link_codes "
                "WHERE phone_user_id = :phone AND expires_at > :now"
            ),
            {"phone": phone_user_id, "now": now},
        )
        return result.first() is not None

    async def delete(self, user_id: UsuarioId) -> None:
        await self._session.execute(
            text("DELETE FROM whatsapp_link_codes WHERE user_id = :user"), {"user": user_id}
        )

    async def failures(self, phone_user_id: UsuarioId, since: datetime) -> int:
        # Até o commit: mensagens simultâneas do mesmo número não passam juntas pelo limite.
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            {"key": f"whatsapp-link:{phone_user_id}"},
        )
        result = await self._session.execute(
            text(
                "SELECT failures FROM whatsapp_link_attempts "
                "WHERE user_id = :user AND window_started_at > :since"
            ),
            {"user": phone_user_id, "since": since},
        )
        total: int | None = result.scalar_one_or_none()
        return 0 if total is None else total

    async def add_failure(self, phone_user_id: UsuarioId, now: datetime, since: datetime) -> None:
        await self._session.execute(
            text(
                "INSERT INTO whatsapp_link_attempts AS a (user_id, failures, window_started_at) "
                "VALUES (:user, 1, :now) ON CONFLICT (user_id) DO UPDATE SET "
                "failures = CASE WHEN a.window_started_at <= :since THEN 1 "
                "ELSE a.failures + 1 END, "
                "window_started_at = CASE WHEN a.window_started_at <= :since "
                "THEN EXCLUDED.window_started_at ELSE a.window_started_at END"
            ),
            {"user": phone_user_id, "now": now, "since": since},
        )
