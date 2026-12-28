"""``LIGAR <código>``: gasta o código e pede o "1" de quem está no WhatsApp.

O código em claro não vai para estado, evento nem log. O fluxo nunca salva nem limpa o
estado da conversa: a pergunta vive só no registro de perguntas, para não atropelar um
cadastro em andamento nem uma captura aguardando confirmação.
"""

from collections.abc import Mapping
from dataclasses import replace
from datetime import timedelta
from typing import ClassVar, Final

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.whatsapp_link import LINK_FLOW, parse_link_command
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.whatsapp_link import ClaimStatus, PhoneSideLinking
from tehia.shared.resultado import Ok, Resultado

# O mesmo prazo do código: depois disso não há o que confirmar.
_VALIDITY: Final = timedelta(minutes=10)
_PREFIX: Final = "comandos.ligar_whatsapp."
_REFUSALS: Final[Mapping[ClaimStatus, str]] = {
    ClaimStatus.INVALID: "codigo_invalido",
    ClaimStatus.TOO_MANY_ATTEMPTS: "muitas_tentativas",
    ClaimStatus.ALREADY_LINKED: "ja_ligado",
}


class FluxoLigarWhatsapp(FluxoPorPassos):
    """A flag ``ligar_whatsapp_ativo`` é vista no roteador; vale também antes do cadastro."""

    nome: ClassVar[str] = LINK_FLOW
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, linking: PhoneSideLinking) -> None:
        self._linking = linking

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        """O comando, ou a resposta à pergunta (chega aqui por não haver estado)."""
        if isinstance(entrada, RespostaOpcao):
            return Ok(await self._answer(entrada.opcao_id, contexto))
        if not isinstance(entrada, MensagemRecebida):
            return Ok([])
        code = parse_link_command(entrada.texto)
        if code is None:
            return Ok([])
        # O golpe "mande este código à Tehia": recusa sem gastar o código.
        if entrada.encaminhada:
            return Ok([_say("encaminhado")])
        status = await self._linking.claim(contexto.usuario.id, code, contexto.agora)
        if status is not ClaimStatus.AWAITING_ANSWER:
            return Ok([_say(_REFUSALS[status])])
        question = self.perguntar(
            ChaveTexto(f"{_PREFIX}pergunta"),
            (ChaveTexto(f"{_PREFIX}opcao_ligar"), ChaveTexto(f"{_PREFIX}opcao_nao")),
            contexto,
            _VALIDITY,
        )
        return Ok([replace(question, text_only=True)])

    async def _answer(self, option: str, contexto: Contexto) -> list[Acao]:
        if option not in ("1", "2"):
            return []
        accept = option == "1"
        if not await self._linking.answer(contexto.usuario.id, accept, contexto.agora):
            return [_say("vencido")]
        return [_say("confirme_na_web" if accept else "nao_ligado")]


def _say(key: str) -> EnviarTexto:
    return EnviarTexto(ChaveTexto(f"{_PREFIX}{key}"))
