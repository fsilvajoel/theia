"""Porta de persistência de acessos, links e sessões.

Todo ``*_digest`` é o HMAC de ``shared.credenciais.digest``; o valor em claro nunca chega aqui.
"""

from datetime import datetime
from typing import Protocol

from tehia.modulos.contas.dominio.access import WebSession
from tehia.shared.ids import UsuarioId


class AccessRepository(Protocol):
    async def save_link(
        self,
        email: str,
        link_digest: str,
        sent_at: datetime,
        expires_at: datetime,
        replace_if_sent_until: datetime,
    ) -> bool:
        """Grava o link do e-mail no lugar do anterior, de forma atômica.

        ``False``, sem mudar nada, se o anterior foi enviado depois de ``replace_if_sent_until``.
        """
        ...

    async def consume_link(self, link_digest: str, now: datetime) -> str | None:
        """Apaga o link ainda válido (``expira_em > now``) e devolve o e-mail; só um consegue."""
        ...

    async def find_or_create_user(self, email: str, now: datetime) -> UsuarioId:
        """Pessoa do e-mail; cria conta ``web`` em cadastro se não houver.

        Trava por e-mail até o fim da transação: dois acessos criam um usuário só.
        """
        ...

    async def create_session(
        self, session_digest: str, user_id: UsuarioId, now: datetime, expires_at: datetime
    ) -> None: ...

    async def find_session(self, session_digest: str, now: datetime) -> WebSession | None:
        """``None`` se não existe, venceu (``expira_em <= now``) ou a pessoa foi apagada."""
        ...

    async def delete_session(self, session_digest: str) -> None: ...

    async def delete_sessions(self, user_id: UsuarioId) -> None: ...

    async def find_email(self, user_id: UsuarioId) -> str | None: ...

    async def complete_registration(
        self, user_id: UsuarioId, now: datetime, timezone: str | None = None
    ) -> None:
        """Grava ``consentiu_em`` (mantém o primeiro) e ativa a conta.

        ``timezone`` só vale no primeiro cadastro de uma conta ``web``; ``None`` mantém o fuso.
        """
        ...

    async def delete_user_data(self, user_id: UsuarioId) -> None:
        """Remove acessos, links dos e-mails da pessoa e sessões."""
        ...
