from dataclasses import dataclass

from tehia.modulos.captura.tarefa.dominio.peso import validar_peso
from tehia.modulos.captura.tarefa.dominio.tarefa import TarefaId
from tehia.modulos.captura.tarefa.providers.repositorio import AlteracaoPeso
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok, Resultado

TAREFA_INDISPONIVEL = Erro(
    codigo="TAREFA_INDISPONIVEL",
    mensagem="Não foi possível alterar o peso desta tarefa.",
)


@dataclass(frozen=True, slots=True)
class AlterarPesoIn:
    usuario_id: UsuarioId
    tarefa_id: TarefaId
    peso: int


class AlterarPesoCasoDeUso:
    def __init__(self, repositorio: AlteracaoPeso) -> None:
        self._repositorio = repositorio

    async def executar(self, entrada: AlterarPesoIn) -> Resultado[None, Erro]:
        resultado = validar_peso(entrada.peso)
        if isinstance(resultado, Err):
            return Err(resultado.erro)
        alterada = await self._repositorio.alterar_peso(
            entrada.usuario_id, entrada.tarefa_id, resultado.valor
        )
        if not alterada:
            return Err(TAREFA_INDISPONIVEL)
        return Ok(None)
