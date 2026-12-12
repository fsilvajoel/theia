"""Porta do livro-razão de pontos: quem conclui uma tarefa lança os pontos por aqui."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa


@dataclass(frozen=True, slots=True)
class LancamentoPontos:
    usuario_id: UsuarioId
    tarefa_id: UUID
    pontos: PesoTarefa
    dia_local: str
    mensagem_id: str | None = None


@dataclass(frozen=True, slots=True)
class SaldoDia:
    pontos_do_dia: int
    lancamento_novo: bool
    sequencia_restaurada: bool = False


class LivroPontosPort(Protocol):
    async def lancar(self, lancamento: LancamentoPontos) -> SaldoDia:
        """Lança no máximo uma vez por tarefa; repetição devolve ``lancamento_novo=False``."""
        ...

    async def saldo(self, usuario_id: UsuarioId, dia_local: str) -> SaldoDia: ...
