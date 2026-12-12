from datetime import datetime
from typing import Protocol

from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.ids import UsuarioId


class RepositorioEstado(Protocol):
    """Persistência do estado da conversa, com expiração por TTL.

    Cada chamada de ``salvar`` grava um único estado por usuário
    (upsert) e renova a expiração para ``agora + TTL_ESTADO``.
    Um estado está expirado quando ``agora`` atinge ou passa
    ``expira_em``.
    """

    async def obter(self, usuario_id: UsuarioId, agora: datetime) -> EstadoConversa | None:
        """Devolve o estado vigente, ou None se não existir ou estiver expirado."""
        ...

    async def salvar(
        self,
        usuario_id: UsuarioId,
        fluxo: str,
        passo: str,
        dados: DadosEstado,
        agora: datetime,
    ) -> EstadoConversa:
        """Grava (ou substitui) o estado e renova o TTL a partir de ``agora``."""
        ...

    async def limpar(self, usuario_id: UsuarioId) -> None:
        """Apaga o estado do usuário; não falha se ele não existir."""
        ...

    async def remover_expirados(self, agora: datetime) -> int:
        """Apaga os estados expirados em ``agora`` e devolve quantos foram apagados."""
        ...
