from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.lembretes import (
    TETO_SEM_RESPOSTA,
    TOQUES_MAXIMOS,
    LembreteAtivo,
    LembretesTarefasPort,
    ProximoToque,
)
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


class FakeRepositorioTarefas(LembretesTarefasPort):
    def __init__(self) -> None:
        self.tarefas: list[Tarefa] = []
        self._toques: dict[UUID, tuple[int, datetime]] = {}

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

    async def registrar_toque(
        self, usuario_id: UsuarioId, tarefa_id: UUID, toque: int, agora: datetime
    ) -> str | None:
        if toque < 1 or toque > TOQUES_MAXIMOS:
            raise ValueError("toque fora de 1..3")
        tarefa = next(
            (t for t in self.tarefas if t.id == tarefa_id and t.usuario_id == usuario_id),
            None,
        )
        if tarefa is None or tarefa.status is not StatusTarefa.PENDENTE:
            return None
        atual = self._toques.get(tarefa_id)
        if atual is not None and atual[0] >= toque:
            return None
        self._toques[tarefa_id] = (toque, agora)
        return tarefa.texto

    async def lembrete_recente(self, usuario_id: UsuarioId) -> LembreteAtivo | None:
        melhor: tuple[UUID, int, datetime] | None = None
        for tarefa in self.tarefas:
            if tarefa.usuario_id != usuario_id or tarefa.status is not StatusTarefa.PENDENTE:
                continue
            entrada = self._toques.get(tarefa.id)
            if entrada is None:
                continue
            if melhor is None or entrada[1] > melhor[2]:
                melhor = (tarefa.id, entrada[0], entrada[1])
        if melhor is None:
            return None
        return LembreteAtivo(tarefa_id=melhor[0], toque=melhor[1])

    async def concluir_lembrada(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        for indice, tarefa in enumerate(self.tarefas):
            if tarefa.id == tarefa_id and tarefa.usuario_id == usuario_id:
                if tarefa.status is StatusTarefa.DESCARTADA:
                    return False
                if tarefa.status is StatusTarefa.PENDENTE:
                    self.tarefas[indice] = replace(
                        tarefa, status=StatusTarefa.FEITA, concluida_em=agora
                    )
                return True
        return False

    async def encerrar_toques(self, usuario_id: UsuarioId, tarefa_id: UUID) -> None:
        for tarefa in self.tarefas:
            if (
                tarefa.id == tarefa_id
                and tarefa.usuario_id == usuario_id
                and tarefa.status is StatusTarefa.PENDENTE
            ):
                # Como no SQL: só muda o toque; sem toque anterior não há lembrete_em.
                existente = self._toques.get(tarefa_id)
                if existente is not None:
                    self._toques[tarefa_id] = (TOQUES_MAXIMOS, existente[1])
                return

    async def registrar_resposta(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        # No fake, não armazenamos lembrete_respondido_em, mas precisamos
        # atualizar o histórico para contar_sem_resposta_consecutivas funcionar.
        # Como o fake não tem histórico persistente, apenas retornamos True.
        return True

    async def contar_sem_resposta_consecutivas(self, usuario_id: UsuarioId) -> int:
        # No fake simplificado, não temos histórico persistente de respostas.
        # Retornamos 0 para não ativar o ritmo reduzido por padrão.
        return 0

    def calcular_proximo_toque(
        self,
        toque_atual: int,
        sem_resposta_consecutivas: int,
        intervalo_reduzido_minutos: int | None,
    ) -> ProximoToque | None:
        if toque_atual >= TOQUES_MAXIMOS:
            return None
        proximo_toque = toque_atual + 1
        if (
            sem_resposta_consecutivas >= TETO_SEM_RESPOSTA
            and intervalo_reduzido_minutos is not None
        ):
            intervalo = intervalo_reduzido_minutos
        else:
            intervalo = 30
        return ProximoToque(
            toque=proximo_toque,
            intervalo_minutos=intervalo,
            devido_em=datetime.min.replace(tzinfo=UTC),
        )
