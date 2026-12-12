from datetime import datetime
from uuid import uuid4

from tehia.shared.conversa.contexto import UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.identidade import IdentidadePort


class FakeIdentidade(IdentidadePort):
    def __init__(self) -> None:
        self._por_chave: dict[tuple[str, str], UsuarioContexto] = {}
        self._por_id: dict[UsuarioId, UsuarioContexto] = {}

    async def identificar(
        self, canal: str, remetente: str, agora: datetime
    ) -> UsuarioContexto:
        existente = self._por_chave.get((canal, remetente))
        if existente is not None:
            return existente
        novo = UsuarioContexto(
            id=UsuarioId(uuid4()),
            status="novo",
            fuso="America/Sao_Paulo",
            destino=remetente,
        )
        self._por_chave[(canal, remetente)] = novo
        self._por_id[novo.id] = novo
        return novo

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None:
        return self._por_id.get(usuario_id)
