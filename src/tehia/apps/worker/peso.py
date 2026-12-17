"""Liga o comando PESO às tarefas do módulo de captura (os módulos não se importam)."""

from uuid import UUID

from tehia.modulos.captura.tarefa.casos_de_uso.alterar_peso import (
    AlterarPesoCasoDeUso,
    AlterarPesoIn,
)
from tehia.modulos.captura.tarefa.dominio.tarefa import TarefaId
from tehia.modulos.captura.tarefa.providers.repositorio import AlteracaoPeso, RepositorioTarefas
from tehia.modulos.comandos.fluxos.peso import FluxoPeso
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.resultado import Resultado


def montar_fluxo_peso(tarefas: RepositorioTarefas, alteracao: AlteracaoPeso) -> FluxoPeso:
    caso = AlterarPesoCasoDeUso(alteracao)

    async def listar(usuario_id: UsuarioId) -> list[TarefaPendente]:
        pendentes = await tarefas.listar_pendentes(usuario_id)
        return [TarefaPendente(t.id, t.texto, t.peso) for t in pendentes]

    async def alterar(
        usuario_id: UsuarioId, tarefa_id: UUID, peso: PesoTarefa
    ) -> Resultado[None, Erro]:
        return await caso.executar(AlterarPesoIn(usuario_id, TarefaId(tarefa_id), peso))

    return FluxoPeso(listar, alterar)
