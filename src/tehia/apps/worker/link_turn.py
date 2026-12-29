"""A pergunta do LIGAR perde a vez quando outra pergunta sai depois dela.

Outra pergunta é uma pergunta com opções registrada ou um estado salvo (o fluxo passou a
esperar resposta). Assim um "1" dado a outro assunto nunca confirma a ligação.
"""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.conversa.estado.infra.repositorio import RepositorioEstadoSQL
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.modulos.perguntas.pergunta.infra.repositorio import (
    PerguntasSQL,
    RepositorioPerguntasSQL,
)
from tehia.shared.conversa.acoes import Perguntar
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.conversa.whatsapp_link import LINK_FLOW
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.perguntas import PerguntaAberta, PerguntasPort


class _States(RepositorioEstado):
    def __init__(self, session: AsyncSession) -> None:
        self._inner = RepositorioEstadoSQL(session)
        self._questions = RepositorioPerguntasSQL(session)

    async def obter(self, usuario_id: UsuarioId, agora: datetime) -> EstadoConversa | None:
        return await self._inner.obter(usuario_id, agora)

    async def salvar(
        self,
        usuario_id: UsuarioId,
        fluxo: str,
        passo: str,
        dados: DadosEstado,
        agora: datetime,
    ) -> EstadoConversa:
        await self._questions.close_open_by_flow(usuario_id, LINK_FLOW, agora)
        return await self._inner.salvar(usuario_id, fluxo, passo, dados, agora)

    async def limpar(self, usuario_id: UsuarioId) -> None:
        await self._inner.limpar(usuario_id)

    async def remover_expirados(self, agora: datetime) -> int:
        return await self._inner.remover_expirados(agora)


class _Questions(PerguntasPort):
    def __init__(self, session: AsyncSession) -> None:
        self._inner = PerguntasSQL(session)
        self._questions = RepositorioPerguntasSQL(session)

    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: Perguntar,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None:
        # Sem commit próprio: vai junto com o do registro da pergunta nova.
        await self._questions.close_open_by_flow(usuario_id, LINK_FLOW, agora)
        await self._inner.registrar(usuario_id, pergunta, opcoes_renderizadas, agora)

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None:
        return await self._inner.por_id(pergunta_id)

    async def abertas(self, usuario_id: UsuarioId, agora: datetime) -> list[PerguntaAberta]:
        return await self._inner.abertas(usuario_id, agora)

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None:
        return await self._inner.aberta_mais_recente(usuario_id, agora)

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool:
        return await self._inner.marcar_respondida(pergunta_id, indice, agora)


class CachedQuestions(PerguntasPort):
    """Lê as perguntas abertas uma vez por job: cada ida ao banco custa caro.

    Qualquer escrita esquece a leitura. A leitura adiantada (``prime``) vale até a
    primeira escrita ou o commit do job.
    """

    def __init__(self, inner: PerguntasPort) -> None:
        self._inner = inner
        self._open: dict[tuple[UsuarioId, datetime], list[PerguntaAberta]] = {}
        self._primed: dict[tuple[UsuarioId, datetime], list[PerguntaAberta]] = {}

    def prime(self, usuario_id: UsuarioId, agora: datetime, opened: list[PerguntaAberta]) -> None:
        self._primed[(usuario_id, agora)] = opened

    def forget_primed(self) -> None:
        """Descarta o adiantado ainda não usado."""
        self._primed.clear()

    async def abertas(self, usuario_id: UsuarioId, agora: datetime) -> list[PerguntaAberta]:
        key = (usuario_id, agora)
        if key not in self._open:
            primed = self._primed.pop(key, None)
            self._open[key] = (
                primed if primed is not None else await self._inner.abertas(usuario_id, agora)
            )
        return self._open[key]

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None:
        return next(iter(await self.abertas(usuario_id, agora)), None)

    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: Perguntar,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None:
        self._open.clear()
        self._primed.clear()
        await self._inner.registrar(usuario_id, pergunta, opcoes_renderizadas, agora)

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None:
        return await self._inner.por_id(pergunta_id)

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool:
        self._open.clear()
        self._primed.clear()
        return await self._inner.marcar_respondida(pergunta_id, indice, agora)


def conversation_stores(
    session: AsyncSession, linking_on: bool
) -> tuple[RepositorioEstado, CachedQuestions]:
    """Estado e perguntas do job; sem a ligação do WhatsApp, os de sempre."""
    if not linking_on:
        return RepositorioEstadoSQL(session), CachedQuestions(PerguntasSQL(session))
    return _States(session), CachedQuestions(_Questions(session))
