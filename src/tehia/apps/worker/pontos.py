"""Montagem do caso de uso de conclusão de tarefa com resgate de sequência."""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.captura.tarefa.casos_de_uso.concluir_tarefa import ConcluirTarefaCasoDeUso
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import RegistrarPontosCasoDeUso
from tehia.modulos.pontuacao.casos_de_uso.resgate import LivroPontosComResgate
from tehia.modulos.pontuacao.infra.repositorio import (
    PontuacaoRepositorioSqlAlchemy,
    RepositorioSequenciasSqlAlchemy,
)
from tehia.shared.portas.relogio import RelogioPort


def montar_concluir_tarefa(sessao: AsyncSession, relogio: RelogioPort) -> ConcluirTarefaCasoDeUso:
    """Monta o caso de uso de conclusão de tarefa com resgate de sequência.

    Usa ``RepositorioTarefasSQL`` para tarefas e ``LivroPontosComResgate``
    sobre ``RegistrarPontosCasoDeUso`` para o livro-razão com resgate.
    """
    tarefas = RepositorioTarefasSQL(sessao)
    pontos_base = RegistrarPontosCasoDeUso(PontuacaoRepositorioSqlAlchemy(sessao))
    pontos_com_resgate = LivroPontosComResgate(pontos_base, RepositorioSequenciasSqlAlchemy(sessao))
    return ConcluirTarefaCasoDeUso(tarefas, pontos_com_resgate, relogio)
