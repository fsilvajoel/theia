from datetime import datetime
from typing import Protocol

from tehia.shared.conversa.acoes import Perguntar
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.perguntas import PerguntaAberta


class RepositorioPerguntas(Protocol):
    """Persistência de perguntas com opções (só rótulos, nunca texto de mensagem)."""

    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: Perguntar,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None: ...

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None: ...

    async def abertas(self, usuario_id: UsuarioId, agora: datetime) -> list[PerguntaAberta]: ...

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None: ...

    async def marcar_respondida(self, pergunta_id: PerguntaId, agora: datetime) -> bool: ...
