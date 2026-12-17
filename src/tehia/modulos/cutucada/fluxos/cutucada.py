"""Cutucada de convite: devolve o texto pronto e o link; a Tehia não escreve a ninguém."""

from collections.abc import Callable, Mapping
from typing import ClassVar, Protocol

from tehia.modulos.cutucada.dominio.links import entry_link, share_link
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.nudge import is_send_for_me
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.invites import InvitesPort
from tehia.shared.resultado import Ok, Resultado

# O texto do convite precisa sair pronto para ir codificado dentro do link.
RenderText = Callable[[ChaveTexto, Mapping[str, str]], str]

_INVITE = ChaveTexto("cutucada.convite")
_READY = ChaveTexto("cutucada.pronta")
_SENDER_IS_YOU = ChaveTexto("cutucada.quem_envia")
_UNAVAILABLE = ChaveTexto("geral.em_breve")
_ENCOURAGEMENT = ChaveTexto("cutucada.incentivo")
_ENCOURAGEMENT_READY = ChaveTexto("cutucada.incentivo_pronto")


class NumberConfig(Protocol):
    def get(self, chave: str) -> str | None: ...


def _is_encouragement(text: str) -> bool:
    return text.strip().casefold().startswith("incentivar")


class FluxoCutucada(FluxoPorPassos):
    nome: ClassVar[str] = "cutucada"
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, invites: InvitesPort, config: NumberConfig, render: RenderText) -> None:
        self._invites = invites
        self._config = config
        self._render = render

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if isinstance(entrada, MensagemRecebida) and _is_encouragement(entrada.texto):
            message = self._render(_ENCOURAGEMENT, {})
            variables = {"convite": message, "link": share_link(message)}
            return Ok([EnviarTexto(_ENCOURAGEMENT_READY, variables)])
        number = self._config.get("numero_tehia")
        if number is None:
            return Ok([EnviarTexto(_UNAVAILABLE)])
        code = await self._invites.get_or_create_code(contexto.usuario.id, contexto.agora)
        message = self._render(_INVITE, {"link": entry_link(number, code)})
        ready = EnviarTexto(_READY, {"convite": message, "link": share_link(message)})
        if isinstance(entrada, MensagemRecebida) and is_send_for_me(entrada.texto):
            return Ok([EnviarTexto(_SENDER_IS_YOU), ready])
        return Ok([ready])
