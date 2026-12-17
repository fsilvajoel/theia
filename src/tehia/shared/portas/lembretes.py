"""Porta do lembrete sobre as tarefas: toques enviados e resposta ao último toque."""

from dataclasses import dataclass
from datetime import datetime
from typing import Final, Protocol
from uuid import UUID

from tehia.shared.ids import UsuarioId

TOQUES_MAXIMOS: Final = 3


@dataclass(frozen=True, slots=True)
class LembreteAtivo:
    """Tarefa pendente que recebeu o toque mais recente da pessoa."""

    tarefa_id: UUID
    toque: int  # último toque registrado, de 1 a ``TOQUES_MAXIMOS``


class LembretesTarefasPort(Protocol):
    async def registrar_toque(
        self, usuario_id: UsuarioId, tarefa_id: UUID, toque: int, agora: datetime
    ) -> str | None:
        """Grava o toque e devolve a descrição da tarefa para o envio.

        Só grava (atômico) se a tarefa é da pessoa, está pendente e ``toque`` é
        maior que o último registrado. ``None``: não enviar (feita, descartada,
        apagada, encerrada no dia ou toque repetido).
        """
        ...

    async def lembrete_recente(self, usuario_id: UsuarioId) -> LembreteAtivo | None:
        """Tarefa pendente da pessoa com o toque mais recente; ``None`` se não há."""
        ...

    async def concluir_lembrada(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        """Marca a tarefa como feita (idempotente); falso se não é da pessoa ou foi descartada."""
        ...

    async def encerrar_toques(self, usuario_id: UsuarioId, tarefa_id: UUID) -> None:
        """Hoje não: nenhum toque novo desta tarefa é gravado; ela segue pendente."""
        ...
