from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Final
from zoneinfo import ZoneInfo

from tehia.modulos.turmas.dominio.turma import (
    AdiadoParaAmanha,
    Inscrito,
    NaFila,
    SituacaoInscricao,
    TurmaId,
)
from tehia.modulos.turmas.providers.repositorio import RepositorioTurmas
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Ok, Resultado

_FUSO: Final = ZoneInfo("America/Sao_Paulo")

TURMA_INEXISTENTE = Erro(codigo="TURMA_INEXISTENTE", mensagem="Essa turma não existe.")


@dataclass(frozen=True, slots=True)
class InscreverIn:
    turma_id: TurmaId
    usuario_id: UsuarioId


class InscreverNaTurmaCasoDeUso:
    """Inscrição idempotente: com vaga inscreve, turma lotada põe na fila de espera.

    Com vaga mas com o limite diário atingido, a pessoa fica para o dia seguinte
    (nada é gravado; ela volta a chamar). O dia é o de America/Sao_Paulo.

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
        if not turma.tem_vaga(await self._repositorio.total_inscritos(turma.id)):
            posicao = await self._repositorio.entrar_na_fila(turma.id, entrada.usuario_id, agora)
            return Ok(NaFila(posicao))
        inicio, fim = _limites_do_dia(agora)
        if not turma.aceita_entrada_hoje(
            await self._repositorio.inscritos_entre(turma.id, inicio, fim)
        ):
            return Ok(AdiadoParaAmanha())
        await self._repositorio.inscrever(turma.id, entrada.usuario_id, agora)
        return Ok(Inscrito())


def _limites_do_dia(agora: datetime) -> tuple[datetime, datetime]:
    inicio = datetime.combine(agora.astimezone(_FUSO).date(), time.min, _FUSO)
    return inicio, inicio + timedelta(days=1)
