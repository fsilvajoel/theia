from dataclasses import replace
from datetime import datetime

from tehia.modulos.captura.tarefa.dominio.tarefa import (
    Conclusao,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.modulos.captura.tarefa.providers.repositorio import AlteracaoPeso, ConclusaoTarefas
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa


class FakeTarefas(AlteracaoPeso, ConclusaoTarefas):
    def __init__(self, *tarefas: Tarefa) -> None:
        self.tarefas = {t.id: t for t in tarefas}

    def _da_pessoa(self, usuario_id: UsuarioId, tarefa_id: TarefaId) -> Tarefa | None:
        tarefa = self.tarefas.get(tarefa_id)
        if tarefa is None or tarefa.usuario_id != usuario_id:
            return None
        return None if tarefa.status is StatusTarefa.DESCARTADA else tarefa

    async def alterar_peso(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, peso: PesoTarefa
    ) -> bool:
        tarefa = self._da_pessoa(usuario_id, tarefa_id)
        if tarefa is None:
            return False
        self.tarefas[tarefa_id] = replace(tarefa, peso=int(peso))
        return True

    async def concluir(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, agora: datetime
    ) -> Conclusao | None:
        tarefa = self._da_pessoa(usuario_id, tarefa_id)
        if tarefa is None:
            return None
        nova = tarefa.status is StatusTarefa.PENDENTE
        if nova:
            self.tarefas[tarefa_id] = replace(tarefa, status=StatusTarefa.FEITA, concluida_em=agora)
        return Conclusao(PesoTarefa(tarefa.peso), agora_concluida=nova)
