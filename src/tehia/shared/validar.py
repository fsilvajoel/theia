from typing import TypeVar

from .erros import Erro
from .resultado import Err, Ok, Resultado

T = TypeVar("T")


def validar(
    *resultados: Resultado[T, Erro],
) -> Resultado[tuple[T, ...], list[Erro]]:
    """Reune os erros de todos os resultados.

    Se houver qualquer Err, devolve todos os erros reunidos.
    Se todos forem Ok, devolve uma tupla com os valores.
    """
    erros: list[Erro] = []
    valores: list[T] = []

    for resultado in resultados:
        match resultado:
            case Ok(valor):
                valores.append(valor)
            case Err(erro):
                erros.append(erro)

    if erros:
        return Err(erros)

    return Ok(tuple(valores))
