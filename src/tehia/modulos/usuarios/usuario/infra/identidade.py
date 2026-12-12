from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.usuarios.usuario.dominio import Usuario
from tehia.modulos.usuarios.usuario.infra.repositorio import RepositorioUsuariosSQL
from tehia.modulos.usuarios.usuario.providers.repositorio import RepositorioUsuarios
from tehia.shared.conversa.contexto import UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.identidade import IdentidadePort


class IdentidadeSQL(IdentidadePort):
    """Identidade sobre o repositório de usuários do Postgres.

    O telefone vai só para o ``destino`` do contexto, em memória:
    nunca entra em log nem em mensagem de erro.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._repositorio: RepositorioUsuarios = RepositorioUsuariosSQL(sessao)

    async def identificar(self, canal: str, remetente: str, agora: datetime) -> UsuarioContexto:
        existente = await self._repositorio.buscar_por_chave(canal, remetente)
        if existente is not None:
            return self._para_contexto(existente)
        criado = await self._repositorio.criar(canal, remetente, agora)
        return self._para_contexto(criado)

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None:
        usuario = await self._repositorio.buscar_por_id(usuario_id)
        if usuario is None:
            return None
        return self._para_contexto(usuario)

    @staticmethod
    def _para_contexto(usuario: Usuario) -> UsuarioContexto:
        return UsuarioContexto(
            id=usuario.id,
            status=usuario.status,
            fuso=usuario.fuso,
            destino=usuario.telefone,
        )
