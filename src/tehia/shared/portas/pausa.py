from datetime import datetime
from typing import Literal, Protocol

from tehia.shared.ids import UsuarioId


class PausaPort(Protocol):
    async def pausar(
        self, usuario_id: UsuarioId, motivo: Literal["crise", "pedido"], agora: datetime
    ) -> None:
        """Muda o status para pausado. Idempotente."""
        ...

    async def retomar(self, usuario_id: UsuarioId, agora: datetime) -> None:
        """Volta de pausado para ativo; qualquer outro status fica como está."""
        ...
