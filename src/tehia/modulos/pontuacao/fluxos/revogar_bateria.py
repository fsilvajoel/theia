"""Fluxo para revogar o consentimento da bateria do dia.

O comando "sem bateria" (ou "parar bateria") dispara este fluxo, que chama
BateriaCasoDeUso.revogar e responde com a chave checkin.bateria.revogado.
"""

from collections.abc import Mapping
from typing import ClassVar, Final

from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok, Resultado

FLUXO_REVOGAR_BATERIA: Final = "bateria_revogar"


class FluxoRevogarBateria(FluxoPorPassos):
    """Revoga o consentimento da bateria do dia."""

    nome: ClassVar[str] = FLUXO_REVOGAR_BATERIA
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, bateria: BateriaCasoDeUso) -> None:
        self._bateria = bateria

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not isinstance(entrada, MensagemRecebida):
            return Ok([])
        await self._bateria.revogar(contexto.usuario.id, contexto.agora)
        return Ok([EnviarTexto(ChaveTexto("checkin.bateria.revogado"))])
