from dataclasses import dataclass

from tehia.modulos.turmas.dominio.turma import Inscrito, NaFila, SituacaoInscricao, TurmaId
from tehia.modulos.turmas.providers.repositorio import RepositorioTurmas
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Ok, Resultado

TURMA_INEXISTENTE = Erro(codigo="TURMA_INEXISTENTE", mensagem="Essa turma não existe.")


@dataclass(frozen=True, slots=True)
class InscreverIn:
    turma_id: TurmaId
    usuario_id: UsuarioId


class InscreverNaTurmaCasoDeUso:
    """Inscrição idempotente: com vaga inscreve, turma lotada põe na fila de espera.

    Não faz commit: a trava da turma dura até o fim da transação de quem chama.
    """

    def __init__(self, repositorio: RepositorioTurmas, relogio: RelogioPort) -> None:
        self._repositorio = repositorio
        self._relogio = relogio

    async def executar(self, entrada: InscreverIn) -> Resultado[SituacaoInscricao, Erro]:
        # A trava vem antes de qualquer leitura: serializa contagem, inscrição e fila.
        turma = await self._repositorio.travar(entrada.turma_id)
        if turma is None:
            return Err(TURMA_INEXISTENTE)
        if await self._repositorio.esta_inscrito(turma.id, entrada.usuario_id):
            return Ok(Inscrito())
        posicao = await self._repositorio.posicao_na_fila(turma.id, entrada.usuario_id)
        if posicao is not None:
            return Ok(NaFila(posicao))
        agora = self._relogio.agora()
        if turma.tem_vaga(await self._repositorio.total_inscritos(turma.id)):
            await self._repositorio.inscrever(turma.id, entrada.usuario_id, agora)
            return Ok(Inscrito())
        return Ok(
            NaFila(await self._repositorio.entrar_na_fila(turma.id, entrada.usuario_id, agora))
        )
