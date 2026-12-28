"""SEM RESUMO e COM RESUMO: liga e desliga o resumo do fim do dia."""

from collections.abc import Mapping
from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.portas.resumo import SummaryPreferencePort
from tehia.shared.resultado import Ok, Resultado


class SummaryOffFlow(FluxoPorPassos):
    nome: ClassVar[str] = "resumo_desligar"
    passos: ClassVar[Mapping[str, str]] = {}
    enabled: ClassVar[bool] = False
    reply: ClassVar[str] = "resumo_dia.desligado"

    def __init__(self, preference: SummaryPreferencePort) -> None:
        self._preference = preference

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        await self._preference.set_summary(contexto.usuario.id, self.enabled)
        return Ok([EnviarTexto(ChaveTexto(self.reply))])


class SummaryOnFlow(SummaryOffFlow):
    nome: ClassVar[str] = "resumo_ligar"
    enabled: ClassVar[bool] = True
    reply: ClassVar[str] = "resumo_dia.ligado"


def summary_flows(preference: SummaryPreferencePort) -> tuple[SummaryOffFlow, SummaryOnFlow]:
    return SummaryOffFlow(preference), SummaryOnFlow(preference)
