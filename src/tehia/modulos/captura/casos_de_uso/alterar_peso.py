from dataclasses import dataclass
from uuid import UUID

from tehia.modulos.captura.dominio.peso import PESO_INVALIDO, validar_peso
from tehia.modulos.captura.providers.repositorio import TarefaRepositorio
from tehia.shared.erros import Erro
from tehia.shared.resultado import Err, Ok, Resultado

TAREFA_INDISPONIVEL = Erro(
    codigo="TAREFA_INDISPONIVEL",
    mensagem="Não foi possível alterar o peso desta tarefa.",
)


@dataclass(frozen=True, slots=True)
class AlterarPesoIn:
    usuario_id: UUID
    tarefa_id: UUID
    peso: int


class AlterarPesoCasoDeUso:
    def __init__(self, repositorio: TarefaRepositorio) -> None:
        self._repositorio = repositorio

    def executar(self, entrada: AlterarPesoIn) -> Resultado[None, Erro]:
        resultado = validar_peso(entrada.peso)
        if isinstance(resultado, Err):
            return Err(PESO_INVALIDO)
        if not self._repositorio.alterar_peso(
            entrada.usuario_id,
            entrada.tarefa_id,
            resultado.valor,
        ):
            return Err(TAREFA_INDISPONIVEL)
        return Ok(None)
