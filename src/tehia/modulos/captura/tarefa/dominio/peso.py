from tehia.shared.erros import Erro
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.resultado import Err, Ok, Resultado

__all__ = ["PESO_INVALIDO", "PesoTarefa", "validar_peso"]


PESO_INVALIDO = Erro(
    codigo="PESO_TAREFA_INVALIDO",
    mensagem="Use somente os pesos leve (1), media (3) ou critica (5).",
)


def validar_peso(valor: int) -> Resultado[PesoTarefa, Erro]:
    if not isinstance(valor, int) or isinstance(valor, bool):
        return Err(PESO_INVALIDO)
    try:
        return Ok(PesoTarefa(valor))
    except ValueError:
        return Err(PESO_INVALIDO)
