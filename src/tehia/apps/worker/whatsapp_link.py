"""Monta a ligação do WhatsApp sobre a sessão do job (worker) ou do pedido (web)."""

from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.account_merge import SqlAccountMerge
from tehia.modulos.contas.casos_de_uso.whatsapp_link import WhatsappLinking
from tehia.modulos.contas.infra.whatsapp_link import SqlWhatsappLinkRepository


def build_whatsapp_linking(session: AsyncSession, secret: str) -> WhatsappLinking:
    """``secret`` é o ``WEB_SEGREDO``: web e worker precisam do mesmo."""
    repository: Final = SqlWhatsappLinkRepository(session)
    return WhatsappLinking(repository, SqlAccountMerge(session), secret)
