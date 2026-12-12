"""Único caminho de conclusão de tarefa: marca como feita e lança os pontos.

Idempotente. Não faz commit: a unidade de trabalho de quem chama grava a conclusão
e o lançamento juntos, ou desfaz os dois.
"""

from dataclasses import dataclass

from tehia.modulos.captura.tarefa.dominio.tarefa import TarefaId
from tehia.modulos.captura.tarefa.providers.repositorio import ConclusaoTarefas
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pontos import LancamentoPontos, LivroPontosPort, SaldoDia
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Ok, Resultado
from tehia.shared.tempo import dia_local

TAREFA_NAO_PONTUAVEL = Erro(
    codigo="TAREFA_NAO_PONTUAVEL",
    mensagem="Não foi possível registrar pontos para esta tarefa.",
)


@dataclass(frozen=True, slots=True)
class ConcluirTarefaIn:
    usuario_id: UsuarioId
    tarefa_id: TarefaId
    fuso: str
    mensagem_id: str | None = None


class ConcluirTarefaCasoDeUso:
    def __init__(
        self, tarefas: ConclusaoTarefas, pontos: LivroPontosPort, relogio: RelogioPort
    ) -> None:
        self._tarefas = tarefas
        self._pontos = pontos
        self._relogio = relogio

    async def executar(self, entrada: ConcluirTarefaIn) -> Resultado[SaldoDia, Erro]:
        """``Ok`` com ``lancamento_novo=False`` se a tarefa já estava concluída."""
        agora = self._relogio.agora()
        conclusao = await self._tarefas.concluir(entrada.usuario_id, entrada.tarefa_id, agora)
        if conclusao is None:
            return Err(TAREFA_NAO_PONTUAVEL)
        hoje = dia_local(agora, entrada.fuso)
        if not conclusao.agora_concluida:
            return Ok(await self._pontos.saldo(entrada.usuario_id, hoje))
        return Ok(
            await self._pontos.lancar(
                LancamentoPontos(
                    usuario_id=entrada.usuario_id,
                    tarefa_id=entrada.tarefa_id,
                    pontos=conclusao.peso,
                    dia_local=hoje,
                    mensagem_id=entrada.mensagem_id,
                )
            )
        )
