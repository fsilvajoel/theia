from datetime import datetime
from typing import Literal, Protocol

from tehia.shared.ids import UsuarioId


class PausaPort(Protocol):
    async def pausar(
        self, usuario_id: UsuarioId, motivo: Literal["crise", "pedido"], agora: datetime
    ) -> None: ...
