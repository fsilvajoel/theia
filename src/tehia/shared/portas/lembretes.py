"""Porta do lembrete sobre as tarefas: toques enviados e resposta ao último toque."""

from dataclasses import dataclass
from datetime import datetime
from typing import Final, Protocol
from uuid import UUID

from tehia.shared.ids import UsuarioId

TOQUES_MAXIMOS: Final = 3
TETO_SEM_RESPOSTA: Final = 2  # ocorrências consecutivas sem resposta para reduzir ritmo


@dataclass(frozen=True, slots=True)
class LembreteAtivo:
    """Tarefa pendente que recebeu o toque mais recente da pessoa."""

    tarefa_id: UUID
    toque: int  # último toque registrado, de 1 a ``TOQUES_MAXIMOS``


@dataclass(frozen=True, slots=True)
class ProximoToque:
    """Informações para agendar o próximo toque."""

    toque: int
    intervalo_minutos: int
    devido_em: datetime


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

    async def registrar_resposta(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        """Registra que o usuário respondeu ao último toque (zera sequência sem resposta).

        Idempotente: se já foi respondido, não faz nada e devolve True.
        """
        ...

    async def contar_sem_resposta_consecutivas(self, usuario_id: UsuarioId) -> int:
        """Conta ocorrências consecutivas de lembrete sem resposta do usuário.

        Considera tarefas pendentes ordenadas por ``lembrete_em`` decrescente.
        Para ao encontrar a primeira com ``lembrete_respondido_em`` não nulo.
        """
        ...

    def calcular_proximo_toque(
        self,
        toque_atual: int,
        sem_resposta_consecutivas: int,
        intervalo_reduzido_minutos: int | None,
    ) -> ProximoToque | None:
        """Calcula quando e com qual intervalo agendar o próximo toque.

        - Se ``toque_atual >= TOQUES_MAXIMOS``: devolve ``None`` (sem próximo toque).
        - Se ``sem_resposta_consecutivas >= TETO_SEM_RESPOSTA`` e ``intervalo_reduzido_minutos``
          for válido (> 30): usa o intervalo reduzido.
        - Caso contrário: usa o intervalo normal de 30 minutos.
        """
        ...
