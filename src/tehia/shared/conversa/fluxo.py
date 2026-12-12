from typing import Protocol

from tehia.shared.conversa.acoes import Acao
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.resultado import Resultado


class Fluxo(Protocol):
    @property
    def nome(self) -> str: ...

    async def iniciar(
        self,
        entrada: Entrada,
        contexto: Contexto,
    ) -> Resultado[list[Acao], list[Erro]]: ...

    async def tratar(
        self,
        entrada: Entrada,
        estado: EstadoConversa,
        contexto: Contexto,
    ) -> Resultado[list[Acao], list[Erro]]: ...
