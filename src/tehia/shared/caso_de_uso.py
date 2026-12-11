from typing import TypeVar

from .erros import Erro
from .resultado import Resultado

In = TypeVar("In")
Out = TypeVar("Out")


class CasoDeUso:
    """Interface de caso de uso.

    Todo caso de uso implementa esta classe base, recebendo apenas portas
    no construtor e expondo um método executar(entrada) -> Resultado[saida, erros].
    """

    def executar(self, entrada: In) -> Resultado[Out, list[Erro]]:
        raise NotImplementedError
