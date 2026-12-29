"""SQL de acessos, links e sessões."""

from datetime import datetime
from typing import Final
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.contas.dominio.access import WebSession
from tehia.modulos.contas.providers.repository import AccessRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.terms import TERMS_VERSION

_LOCK_EMAIL: Final = text("SELECT pg_advisory_xact_lock(hashtext('contas:' || :email))")


class SqlAccessRepository(AccessRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_link(
        self,
        email: str,
        link_digest: str,
        sent_at: datetime,
        expires_at: datetime,
        replace_if_sent_until: datetime,
    ) -> bool:
        """``INSERT ... ON CONFLICT (email) DO UPDATE ... WHERE enviado_em <= ...``."""
        # Link vencido guarda o e-mail de quem talvez nunca entre: não se acumula.
        await self._session.execute(
            text("DELETE FROM links_entrada WHERE expira_em <= :now"), {"now": sent_at}
        )
        result = await self._session.execute(
            text(
                "INSERT INTO links_entrada (email, resumo, enviado_em, expira_em) "
                "VALUES (:email, :digest, :sent, :expires) ON CONFLICT (email) DO UPDATE "
                "SET resumo = EXCLUDED.resumo, enviado_em = EXCLUDED.enviado_em, "
                "expira_em = EXCLUDED.expira_em "
                "WHERE links_entrada.enviado_em <= :until RETURNING email"
            ),
            {
                "email": email,
                "digest": link_digest,
                "sent": sent_at,
                "expires": expires_at,
                "until": replace_if_sent_until,
            },
        )
        return result.first() is not None

    async def consume_link(self, link_digest: str, now: datetime) -> str | None:
        """``DELETE ... WHERE resumo = :r AND expira_em > :now RETURNING email``."""
        result = await self._session.execute(
            text(
                "DELETE FROM links_entrada WHERE resumo = :digest AND expira_em > :now "
                "RETURNING email"
            ),
            {"digest": link_digest, "now": now},
        )
        email: str | None = result.scalar_one_or_none()
        return email

    async def find_or_create_user(self, email: str, now: datetime) -> UsuarioId:
        """``pg_advisory_xact_lock(hashtext('contas:' || email))`` antes de buscar ou criar."""
        await self._session.execute(_LOCK_EMAIL, {"email": email})
        result = await self._session.execute(
            text("SELECT usuario_id FROM acessos WHERE tipo = 'email' AND identificador = :email"),
            {"email": email},
        )
        found = result.scalar_one_or_none()
        if found is not None:
            return UsuarioId(found)
        user_id = UsuarioId(uuid4())
        await self._session.execute(
            text(
                "INSERT INTO usuarios (id, canal, status, criado_em) "
                "VALUES (:user, 'web', 'em_cadastro', :now)"
            ),
            {"user": user_id, "now": now},
        )
        await self._session.execute(
            text(
                "INSERT INTO acessos (tipo, identificador, usuario_id, criado_em) "
                "VALUES ('email', :email, :user, :now)"
            ),
            {"email": email, "user": user_id, "now": now},
        )
        return user_id

    async def create_session(
        self, session_digest: str, user_id: UsuarioId, now: datetime, expires_at: datetime
    ) -> None:
        """Grava a sessão."""
        await self._session.execute(
            text("DELETE FROM sessoes_web WHERE expira_em <= :now"), {"now": now}
        )
        await self._session.execute(
            text(
                "INSERT INTO sessoes_web (resumo, usuario_id, criada_em, expira_em) "
                "VALUES (:digest, :user, :now, :expires)"
            ),
            {"digest": session_digest, "user": user_id, "now": now, "expires": expires_at},
        )

    async def find_session(self, session_digest: str, now: datetime) -> WebSession | None:
        """Sessão válida, com fuso e cadastro lidos de ``usuarios``."""
        result = await self._session.execute(
            text(
                "SELECT s.usuario_id, u.fuso, u.consentiu_em FROM sessoes_web s "
                "JOIN usuarios u ON u.id = s.usuario_id "
                "WHERE s.resumo = :digest AND s.expira_em > :now"
            ),
            {"digest": session_digest, "now": now},
        )
        row = result.mappings().one_or_none()
        if row is None:
            return None
        return WebSession(
            UsuarioId(row["usuario_id"]), row["fuso"], row["consentiu_em"] is not None
        )

    async def delete_session(self, session_digest: str) -> None:
        """Apaga uma sessão."""
        await self._session.execute(
            text("DELETE FROM sessoes_web WHERE resumo = :digest"), {"digest": session_digest}
        )

    async def delete_sessions(self, user_id: UsuarioId) -> None:
        """Apaga as sessões da pessoa."""
        await self._session.execute(
            text("DELETE FROM sessoes_web WHERE usuario_id = :user"), {"user": user_id}
        )

    async def find_email(self, user_id: UsuarioId) -> str | None:
        """E-mail em ``acessos``."""
        result = await self._session.execute(
            text("SELECT identificador FROM acessos WHERE usuario_id = :user AND tipo = 'email'"),
            {"user": user_id},
        )
        email: str | None = result.scalars().first()
        return email

    async def complete_registration(
        self, user_id: UsuarioId, now: datetime, timezone: str | None = None
    ) -> None:
        """Aceite e status ``ativo``."""
        await self._session.execute(
            text(
                "UPDATE usuarios SET consentiu_em = COALESCE(consentiu_em, :now), "
                # Quem já tinha aceitado fica com a versão que tinha (ou nenhuma).
                "termo_versao = CASE WHEN consentiu_em IS NULL THEN CAST(:version AS TEXT) "
                "ELSE termo_versao END, "
                "status = CASE WHEN status IN ('novo', 'em_cadastro') THEN 'ativo' "
                "ELSE status END, "
                # À direita valem os valores antigos: ``consentiu_em`` nulo é o primeiro cadastro.
                "fuso = CASE WHEN consentiu_em IS NULL AND canal = 'web' "
                "THEN COALESCE(CAST(:timezone AS TEXT), fuso) ELSE fuso END "
                "WHERE id = :user"
            ),
            {"user": user_id, "now": now, "timezone": timezone, "version": TERMS_VERSION},
        )

    async def delete_user_data(self, user_id: UsuarioId) -> None:
        """Lê os e-mails em ``acessos`` antes de apagar os links."""
        result = await self._session.execute(
            text(
                "SELECT identificador FROM acessos WHERE usuario_id = :user AND tipo = 'email' "
                "ORDER BY identificador"
            ),
            {"user": user_id},
        )
        for email in result.scalars().all():
            # Mesma ordem do ``confirm`` (linha do link, depois a trava): sem deadlock,
            # e um link sendo gasto agora termina antes de as sessões serem apagadas.
            await self._session.execute(
                text("DELETE FROM links_entrada WHERE email = :email"), {"email": email}
            )
            await self._session.execute(_LOCK_EMAIL, {"email": email})
        await self._session.execute(
            text("DELETE FROM acessos WHERE usuario_id = :user"), {"user": user_id}
        )
        await self.delete_sessions(user_id)
