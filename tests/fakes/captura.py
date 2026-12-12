from collections.abc import Sequence
from datetime import datetime
from uuid import uuid4

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, StatusTarefa, Tarefa, TarefaId
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Resultado


class FakeExtrator:
    """Extrator de tarefas com resultado fixo (padrão: não entendeu)."""

    def __init__(self, resultado: Resultado[list[TarefaExtraida], Erro] | None = None) -> None:
        self.resultado: Resultado[list[TarefaExtraida], Erro] = (
            resultado
            if resultado is not None
            else Err(Erro("captura.extracao_invalida", "sem tarefas"))
        )
        self.chamadas: list[tuple[UsuarioId, str]] = []

    async def executar(
        self, usuario_id: UsuarioId, texto: str, agora: datetime | None = None
    ) -> Resultado[list[TarefaExtraida], Erro]:
        self.chamadas.append((usuario_id, texto))
        return self.resultado


class FakeRepositorioTarefas:
    def __init__(self) -> None:
        self.tarefas: list[Tarefa] = []

    async def criar(
        self, usuario_id: UsuarioId, tarefas: Sequence[NovaTarefa], agora: datetime
    ) -> list[Tarefa]:
        criadas = [
            Tarefa(
                id=TarefaId(uuid4()),
                usuario_id=usuario_id,
                texto=t.texto,
                origem=t.origem,
                status=StatusTarefa.PENDENTE,
                peso=t.peso,
                quando=t.quando,
                criada_em=agora,
            )
            for t in tarefas
        ]
        self.tarefas.extend(criadas)
        return criadas

    async def por_id(self, tarefa_id: TarefaId) -> Tarefa | None:
        return next((t for t in self.tarefas if t.id == tarefa_id), None)

    async def listar_pendentes(self, usuario_id: UsuarioId) -> list[Tarefa]:
        return [t for t in self.tarefas if t.usuario_id == usuario_id]

    async def marcar_status(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, status: StatusTarefa
    ) -> bool:
        return False
