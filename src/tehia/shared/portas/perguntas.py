from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from tehia.shared.conversa.acoes import Perguntar
from tehia.shared.ids import PerguntaId, UsuarioId


@dataclass(frozen=True, slots=True)
class PerguntaAberta:
    pergunta_id: PerguntaId
    usuario_id: UsuarioId
    fluxo: str
    opcoes: tuple[str, ...]
    criada_em: datetime
    expira_em: datetime
    respondida_em: datetime | None


class PerguntasPort(Protocol):
    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: Perguntar,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None: ...

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None: ...

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None: ...

    async def abertas(self, usuario_id: UsuarioId, agora: datetime) -> list[PerguntaAberta]:
        """Perguntas sem resposta e não vencidas, da mais nova para a mais antiga (até 10)."""
        ...

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool: ...
