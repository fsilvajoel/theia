from datetime import datetime
from typing import Protocol

from tehia.modulos.usuarios.usuario.dominio import Usuario
from tehia.shared.ids import UsuarioId


class RepositorioUsuarios(Protocol):
    """Persistência de usuários por canal e telefone."""

    async def buscar_por_chave(self, canal: str, telefone: str) -> Usuario | None:
        """Devolve o usuário da chave (canal, telefone), ou None se não existir."""
        ...

    async def criar(self, canal: str, telefone: str, agora: datetime) -> Usuario:
        """Cria o usuário com status novo, ou devolve o que já existe na chave."""
        ...

    async def buscar_por_id(self, usuario_id: UsuarioId) -> Usuario | None:
        """Devolve o usuário pelo id, ou None se não existir."""
        ...
