"""Só baixa o áudio de quem já aceitou o termo."""

from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.modulos.usuarios.usuario.infra.repositorio import RepositorioUsuariosSQL
from tehia.shared.portas.canal import MensagemRecebida

from .tarefas import BaixadorAudio

# Recebe canal e remetente; número desconhecido conta como sem aceite.
HasConsent = Callable[[str, str], Awaitable[bool]]


def consent_lookup(sessions: async_sessionmaker[AsyncSession]) -> HasConsent:
    async def has_consent(channel: str, sender: str) -> bool:
        async with sessions() as session:
            user = await RepositorioUsuariosSQL(session).buscar_por_chave(channel, sender)
        return user is not None and user.consentiu_em is not None

    return has_consent


class ConsentedAudioDownloader(BaixadorAudio):
    """Sem aceite devolve ``None`` sem chamar o canal; o motor responde pedindo texto."""

    def __init__(self, inner: BaixadorAudio, has_consent: HasConsent) -> None:
        self._inner = inner
        self._has_consent = has_consent

    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None:
        if not await self._has_consent(mensagem.canal, mensagem.remetente):
            return None
        return await self._inner.baixar(mensagem)
