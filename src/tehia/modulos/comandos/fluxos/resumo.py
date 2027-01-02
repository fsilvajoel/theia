"""SEM RESUMO, COM RESUMO e RESUMO 20:00: liga, desliga e muda o horário do resumo."""

from collections.abc import Mapping
from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.summary_command import parse_summary_command
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida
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


class SummaryTimeFlow(FluxoPorPassos):
    """Escolher um horário também liga o resumo."""

    nome: ClassVar[str] = "resumo_horario"
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, preference: SummaryPreferencePort) -> None:
        self._preference = preference

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        text = entrada.texto if isinstance(entrada, MensagemRecebida) else ""
        command = parse_summary_command(text)
        if command is None or command.at is None:
            return Ok([EnviarTexto(ChaveTexto("resumo_dia.horario_invalido"))])
        await self._preference.set_summary(contexto.usuario.id, True)
        await self._preference.set_time(contexto.usuario.id, command.at)
        chosen = {"hora": f"{command.at:%H:%M}"}
        return Ok([EnviarTexto(ChaveTexto("resumo_dia.horario_definido"), chosen)])


def summary_flows(
    preference: SummaryPreferencePort,
) -> tuple[SummaryOffFlow, SummaryOnFlow, SummaryTimeFlow]:
    return (
        SummaryOffFlow(preference),
        SummaryOnFlow(preference),
        SummaryTimeFlow(preference),
    )
