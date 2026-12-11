from datetime import datetime
from typing import Protocol

from tehia.shared.conversa.contexto import UsuarioContexto
from tehia.shared.ids import UsuarioId


class IdentidadePort(Protocol):
    async def identificar(
        self, canal: str, remetente: str, agora: datetime
    ) -> UsuarioContexto: ...

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None: ...
