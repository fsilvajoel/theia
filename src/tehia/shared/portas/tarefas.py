"""Porta das tarefas vistas por outros módulos (listar pendentes e mudar o peso)."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.resultado import Resultado


@dataclass(frozen=True, slots=True)
class TarefaPendente:
    id: UUID
    descricao: str
    peso: int
    quando: datetime | None = None


ListarPendentes = Callable[[UsuarioId], Awaitable[list[TarefaPendente]]]
AlterarPeso = Callable[[UsuarioId, UUID, PesoTarefa], Awaitable[Resultado[None, Erro]]]
