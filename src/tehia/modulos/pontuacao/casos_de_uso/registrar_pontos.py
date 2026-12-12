from dataclasses import dataclass
from uuid import UUID

from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio
from tehia.shared.erros import Erro
from tehia.shared.portas.tarefas import TarefaConclusaoPort
from tehia.shared.resultado import Err, Ok, Resultado

TAREFA_NAO_PONTUAVEL = Erro(
    codigo="TAREFA_NAO_PONTUAVEL",
    mensagem="Não foi possível registrar pontos para esta tarefa.",
)


@dataclass(frozen=True, slots=True)
class RegistrarPontosIn:
    usuario_id: UUID
    tarefa_id: UUID
    dia_local: str
    mensagem_id: str | None = None


@dataclass(frozen=True, slots=True)
class RegistrarPontosOut:
    pontos_do_dia: int
    lancamento_novo: bool


class RegistrarPontosCasoDeUso:
    def __init__(
        self,
        tarefas: TarefaConclusaoPort,
        repositorio: PontuacaoRepositorio,
    ) -> None:
        self._tarefas = tarefas
        self._repositorio = repositorio

    def executar(self, entrada: RegistrarPontosIn) -> Resultado[RegistrarPontosOut, Erro]:
        peso = self._tarefas.concluir(entrada.usuario_id, entrada.tarefa_id)
        if peso is None:
            return Err(TAREFA_NAO_PONTUAVEL)
        evento = PontoEvento.criar(
            usuario_id=entrada.usuario_id,
            tarefa_id=entrada.tarefa_id,
            pontos=peso,
            dia_local=entrada.dia_local,
            mensagem_id=entrada.mensagem_id,
        )
        lancamento_novo = self._repositorio.registrar(evento)
        pontos = self._repositorio.pontos_do_dia(entrada.usuario_id, entrada.dia_local)
        return Ok(
            RegistrarPontosOut(
                pontos_do_dia=pontos,
                lancamento_novo=lancamento_novo,
            )
        )
