from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable, Mapping
from datetime import timedelta
from typing import ClassVar, cast
from uuid import uuid4

from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId
from tehia.shared.resultado import Ok, Resultado

Passo = Callable[
    [Entrada, EstadoConversa, Contexto],
    Awaitable[Resultado[list[Acao], list[Erro]]],
]


class FluxoPorPassos(ABC):
    """Fluxo despachado por passos, conforme o estado da conversa.

    Cada subclasse declara ``nome`` e ``passos`` (passo -> nome do método
    da instância). O ``tratar`` chama o método do passo atual; passo
    desconhecido limpa o estado e pede para recomeçar.
    """

    nome: ClassVar[str]
    passos: ClassVar[Mapping[str, str]]

    @abstractmethod
    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        """Começa o fluxo a partir de uma entrada inicial."""

    async def tratar(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        nome_metodo = self.passos.get(estado.passo)
        if nome_metodo is None:
            return _recomecar()
        metodo = getattr(self, nome_metodo, None)
        if not callable(metodo):
            return _recomecar()
        passo = cast(Passo, metodo)
        return await passo(entrada, estado, contexto)

    def salvar(self, passo: str, dados: DadosEstado) -> SalvarEstado:
        """Carimba o nome deste fluxo na ação de salvar o estado."""
        return SalvarEstado(fluxo=self.nome, passo=passo, dados=dados)

    def perguntar(
        self,
        chave: ChaveTexto,
        opcoes: tuple[ChaveTexto, ...],
        contexto: Contexto,
        validade: timedelta,
    ) -> Perguntar:
        """Carimba o nome deste fluxo e define a expiração da pergunta."""
        return Perguntar(
            pergunta_id=PerguntaId(uuid4()),
            fluxo=self.nome,
            chave=chave,
            opcoes=opcoes,
            expira_em=contexto.agora + validade,
        )


def _recomecar() -> Resultado[list[Acao], list[Erro]]:
    return Ok([LimparEstado(), EnviarTexto(ChaveTexto("geral.recomecar"))])
