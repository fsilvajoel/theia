from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import uuid4

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.identidade import IdentidadePort, UsuarioIdentidade


@dataclass(frozen=True, slots=True)
class FakeUsuarioIdentidade:
    id: UsuarioId
    status: Literal["novo", "em_cadastro", "ativo", "pausado"]
    fuso: str
    destino: str


@dataclass
class FakeIdentidade(IdentidadePort):
    usuarios_por_remetente: dict[tuple[str, str], FakeUsuarioIdentidade] = field(
        default_factory=dict
    )

    async def identificar(self, canal: str, remetente: str, agora: datetime) -> UsuarioIdentidade:
        chave = (canal, remetente)
        usuario = self.usuarios_por_remetente.get(chave)
        if usuario is None:
            usuario = FakeUsuarioIdentidade(
                id=UsuarioId(uuid4()),
                status="novo",
                fuso="UTC",
                destino=remetente,
            )
            self.usuarios_por_remetente[chave] = usuario
        return usuario

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioIdentidade | None:
        return next(
            (
                usuario
                for usuario in self.usuarios_por_remetente.values()
                if usuario.id == usuario_id
            ),
            None,
        )
