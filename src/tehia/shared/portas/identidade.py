from datetime import datetime
from typing import Literal, Protocol

from tehia.shared.ids import UsuarioId


class UsuarioIdentidade(Protocol):
    @property
    def id(self) -> UsuarioId: ...

    @property
    def status(self) -> Literal["novo", "em_cadastro", "ativo", "pausado"]: ...

    @property
    def fuso(self) -> str: ...

    @property
    def destino(self) -> str: ...


class IdentidadePort(Protocol):
    async def identificar(
        self, canal: str, remetente: str, agora: datetime
    ) -> UsuarioIdentidade: ...

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioIdentidade | None: ...
