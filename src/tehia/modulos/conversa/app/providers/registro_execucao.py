from datetime import datetime
from typing import Protocol


class RegistroExecucao(Protocol):
    """Registro idempotente das ações da fase 2 já executadas.

    Cada chave marcada uma vez não é executada de novo: rodar a fase 2
    duas vezes com a mesma chave resulta em um único envio. Desmarcar
    uma chave permite que ela seja marcada (e executada) de novo, por
    exemplo depois de uma falha que pede nova tentativa.
    """

    async def marcar(self, chave: str, agora: datetime) -> bool:
        """Marca a chave como executada; True se era nova, False se já existia."""
        ...

    async def desmarcar(self, chave: str) -> None:
        """Remove a marca da chave; não falha se ela não existir."""
        ...
