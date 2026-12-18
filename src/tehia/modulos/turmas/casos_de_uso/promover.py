from dataclasses import dataclass
from typing import Final

from tehia.modulos.turmas.dominio.turma import TurmaId
from tehia.modulos.turmas.providers.repositorio import RepositorioTurmas
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Ok, Resultado

TURMA_INEXISTENTE = Erro(codigo="TURMA_INEXISTENTE", mensagem="Essa turma não existe.")


@dataclass(frozen=True, slots=True)
class PromoverIn:
    turma_id: TurmaId


class PromoverNaTurmaCasoDeUso:
    """Promove o primeiro da fila de espera quando há vaga na turma.

    Só a promoção: o aviso pelo canal fica para outra tarefa.
    Não faz commit: a trava da turma dura até o fim da transação de quem chama.
    """

    def __init__(self, repositorio: RepositorioTurmas, relogio: RelogioPort) -> None:
        self._repositorio = repositorio
        self._relogio = relogio

    async def executar(self, entrada: PromoverIn) -> Resultado[UsuarioId | None, Erro]:
        # A trava vem antes de qualquer leitura: serializa contagem, fila e inscrição.
        turma = await self._repositorio.travar(entrada.turma_id)
        if turma is None:
            return Err(TURMA_INEXISTENTE)
        if not turma.tem_vaga(await self._repositorio.total_inscritos(turma.id)):
            return Ok(None)
        usuario_id = await self._repositorio.primeiro_da_fila(turma.id)
        if usuario_id is None:
            return Ok(None)
        await self._repositorio.sair_da_fila(turma.id, usuario_id)
        agora = self._relogio.agora()
        await self._repositorio.inscrever(turma.id, usuario_id, agora)
        return Ok(usuario_id)
