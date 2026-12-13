from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from tehia.shared.conversa.contexto import StatusUsuario
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pausa import PausaPort


@dataclass
class FakePausa(PausaPort):
    pausas: list[tuple[UsuarioId, Literal["crise", "pedido"], datetime]] = field(
        default_factory=list
    )
    retomadas: list[tuple[UsuarioId, datetime]] = field(default_factory=list)
    status: dict[UsuarioId, StatusUsuario] = field(default_factory=dict)

    def status_de(self, usuario_id: UsuarioId) -> StatusUsuario:
        return self.status.get(usuario_id, "ativo")

    async def pausar(
        self, usuario_id: UsuarioId, motivo: Literal["crise", "pedido"], agora: datetime
    ) -> None:
        self.pausas.append((usuario_id, motivo, agora))
        # Como o SQL: sem cadastro (novo/em_cadastro) o status não muda.
        if self.status_de(usuario_id) in ("ativo", "pausado"):
            self.status[usuario_id] = "pausado"

    async def retomar(self, usuario_id: UsuarioId, agora: datetime) -> None:
        self.retomadas.append((usuario_id, agora))
        if self.status_de(usuario_id) == "pausado":
            self.status[usuario_id] = "ativo"
