from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from tehia.shared.ids import PerguntaId, UsuarioId


class PerguntaRegistravel(Protocol):
    @property
    def pergunta_id(self) -> PerguntaId: ...

    @property
    def fluxo(self) -> str: ...

    @property
    def expira_em(self) -> datetime: ...


@dataclass(frozen=True, slots=True)
class PerguntaAberta:
    pergunta_id: PerguntaId
    usuario_id: UsuarioId
    fluxo: str
    opcoes: tuple[str, ...]
    criada_em: datetime
    expira_em: datetime
    respondida_em: datetime | None = None


class PerguntasPort(Protocol):
    async def registrar(
        self,
        usuario_id: UsuarioId,
        pergunta: PerguntaRegistravel,
        opcoes_renderizadas: tuple[str, ...],
        agora: datetime,
    ) -> None: ...

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None: ...

    async def aberta_mais_recente(
        self, usuario_id: UsuarioId, agora: datetime
    ) -> PerguntaAberta | None: ...

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool: ...
