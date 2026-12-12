from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pontos import LancamentoPontos, LivroPontosPort, SaldoDia


class RegistrarPontosCasoDeUso(LivroPontosPort):
    """Livro-razão de pontos: um lançamento por tarefa, com o peso do momento."""

    def __init__(self, repositorio: PontuacaoRepositorio) -> None:
        self._repositorio = repositorio

    async def lancar(self, lancamento: LancamentoPontos) -> SaldoDia:
        novo = await self._repositorio.registrar(
            PontoEvento.criar(
                usuario_id=lancamento.usuario_id,
                tarefa_id=lancamento.tarefa_id,
                pontos=lancamento.pontos,
                dia_local=lancamento.dia_local,
                mensagem_id=lancamento.mensagem_id,
            )
        )
        pontos = await self._repositorio.pontos_do_dia(lancamento.usuario_id, lancamento.dia_local)
        return SaldoDia(pontos_do_dia=pontos, lancamento_novo=novo)

    async def saldo(self, usuario_id: UsuarioId, dia_local: str) -> SaldoDia:
        pontos = await self._repositorio.pontos_do_dia(usuario_id, dia_local)
        return SaldoDia(pontos_do_dia=pontos, lancamento_novo=False)
