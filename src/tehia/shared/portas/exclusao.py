from dataclasses import dataclass
from typing import Protocol

from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class TitularDados:
    """Quem pediu a exclusão; canal e telefone só em memória, nunca em log.

    São ``None`` quando a linha do usuário já não existe: aí só o id serve de chave.
    """

    usuario_id: UsuarioId
    canal: str | None
    telefone: str | None


class ApagadorDadosPort(Protocol):
    """Apaga os dados de um titular nas tabelas de um dono (módulo ou adaptador)."""

    async def apagar(self, titular: TitularDados) -> None:
        """Idempotente. Não faz commit: a transação é de quem chama."""
        ...
