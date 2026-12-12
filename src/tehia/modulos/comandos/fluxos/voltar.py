from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, Retomar
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.resultado import Ok, Resultado


class FluxoVoltar(FluxoPorPassos):
    """VOLTAR: de pausado para ativo e confirma; fora da pausa só avisa."""

    nome: ClassVar[str] = "voltar"
    passos: ClassVar[dict[str, str]] = {}

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if contexto.usuario.status != "pausado":
            return Ok([EnviarTexto(ChaveTexto("comandos.voltar.ja_ativo"))])
        return Ok([Retomar(), EnviarTexto(ChaveTexto("comandos.voltar.confirmacao"))])
