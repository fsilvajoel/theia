from dataclasses import replace
from datetime import datetime
from uuid import uuid4

from tehia.shared.conversa.contexto import StatusUsuario, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.identidade import IdentidadePort


class FakeIdentidade(IdentidadePort):
    def __init__(self, consented: bool = True) -> None:
        self.consented = consented
        self._por_chave: dict[tuple[str, str], UsuarioContexto] = {}
        self._por_id: dict[UsuarioId, UsuarioContexto] = {}

    async def identificar(self, canal: str, remetente: str, agora: datetime) -> UsuarioContexto:
        existente = self._por_chave.get((canal, remetente))
        if existente is not None:
            return existente
        novo = UsuarioContexto(
            id=UsuarioId(uuid4()),
            status="novo",
            fuso="America/Sao_Paulo",
            destino=remetente,
            consented=self.consented,
        )
        self._por_chave[(canal, remetente)] = novo
        self._por_id[novo.id] = novo
        return novo

    async def set_status(
        self, channel: str, sender: str, status: StatusUsuario, now: datetime
    ) -> None:
        """Ajusta o status de um usuário, criando-o se ainda não existir."""
        user = replace(await self.identificar(channel, sender, now), status=status)
        self._por_chave[(channel, sender)] = user
        self._por_id[user.id] = user

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None:
        return self._por_id.get(usuario_id)
