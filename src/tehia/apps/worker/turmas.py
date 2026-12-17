"""Liga o cadastro à turma do desafio (os módulos não se importam)."""

from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.turmas.casos_de_uso.inscrever import InscreverIn, InscreverNaTurmaCasoDeUso
from tehia.modulos.turmas.dominio.turma import AdiadoParaAmanha, Inscrito, NaFila, TurmaId
from tehia.modulos.turmas.infra.repositorio import RepositorioTurmasSqlAlchemy
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.turmas import ReservarVaga, SituacaoVaga
from tehia.shared.resultado import Err, Ok, Resultado

# Turma 1 (02/01/2027), inserida pela migração 0013.
TURMA_ATUAL: Final = TurmaId(1)


def montar_reservar_vaga(sessao: AsyncSession, relogio: RelogioPort) -> ReservarVaga:
    caso = InscreverNaTurmaCasoDeUso(RepositorioTurmasSqlAlchemy(sessao), relogio)

    async def reservar(usuario_id: UsuarioId) -> Resultado[SituacaoVaga, list[Erro]]:
        resultado = await caso.executar(InscreverIn(TURMA_ATUAL, usuario_id))
        if isinstance(resultado, Err):
            return Err([resultado.erro])
        match resultado.valor:
            case Inscrito():
                return Ok(SituacaoVaga.GARANTIDA)
            case NaFila():
                return Ok(SituacaoVaga.FILA_DE_ESPERA)
            case AdiadoParaAmanha():
                return Ok(SituacaoVaga.AMANHA)

    return reservar
