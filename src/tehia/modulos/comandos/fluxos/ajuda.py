from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.resultado import Ok, Resultado


class FluxoAjuda(FluxoPorPassos):
    """AJUDA: lista os comandos disponíveis em frases curtas."""

    nome: ClassVar[str] = "ajuda"
    passos: ClassVar[dict[str, str]] = {}

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok([EnviarTexto(ChaveTexto("comandos.ajuda.lista"))])
