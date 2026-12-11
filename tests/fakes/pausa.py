from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pausa import PausaPort


@dataclass
class FakePausa(PausaPort):
    pausas: list[tuple[UsuarioId, Literal["crise", "pedido"], datetime]] = field(
        default_factory=list
    )

    async def pausar(
        self, usuario_id: UsuarioId, motivo: Literal["crise", "pedido"], agora: datetime
    ) -> None:
        self.pausas.append((usuario_id, motivo, agora))
