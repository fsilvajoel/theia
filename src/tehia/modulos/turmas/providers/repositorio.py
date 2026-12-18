from datetime import datetime
from typing import Protocol

from tehia.modulos.turmas.dominio.turma import Turma, TurmaId
from tehia.shared.ids import UsuarioId


class RepositorioTurmas(Protocol):
    async def travar(self, turma_id: TurmaId) -> Turma | None:
        """Trava a turma até o fim da transação de quem chama; ``None`` se não existe."""
        ...

    async def esta_inscrito(self, turma_id: TurmaId, usuario_id: UsuarioId) -> bool: ...

    async def total_inscritos(self, turma_id: TurmaId) -> int: ...

    async def inscritos_entre(self, turma_id: TurmaId, inicio: datetime, fim: datetime) -> int:
        """Inscrições feitas no intervalo ``[inicio, fim)``."""
        ...

    async def inscrever(
        self, turma_id: TurmaId, usuario_id: UsuarioId, agora: datetime
    ) -> None: ...

    async def posicao_na_fila(self, turma_id: TurmaId, usuario_id: UsuarioId) -> int | None:
        """Posição por ordem de chegada, começando em 1; ``None`` se não está na fila."""
        ...

    async def entrar_na_fila(
        self, turma_id: TurmaId, usuario_id: UsuarioId, agora: datetime
    ) -> int:
        """Põe a pessoa no fim da fila e devolve a posição dela."""
        ...

    async def primeiro_da_fila(self, turma_id: TurmaId) -> UsuarioId | None:
        """Usuário de menor id na fila de espera da turma; ``None`` se a fila estiver vazia."""
        ...

    async def sair_da_fila(self, turma_id: TurmaId, usuario_id: UsuarioId) -> None:
        """Remove o usuário da fila de espera da turma."""
        ...
