"""``LIGAR <código>``: gasta o código e pede o "sim" de quem está no WhatsApp.

O código em claro não vai para estado, evento nem log.
"""

from collections.abc import Mapping
from typing import ClassVar

from tehia.shared.conversa.acoes import Acao
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.portas.whatsapp_link import PhoneSideLinking
from tehia.shared.resultado import Resultado


class FluxoLigarWhatsapp(FluxoPorPassos):
    """A flag ``ligar_whatsapp_ativo`` é vista no roteador; vale também antes do cadastro."""

    nome: ClassVar[str] = "ligar_whatsapp"
    passos: ClassVar[Mapping[str, str]] = {"confirmacao": "_confirm_step"}

    def __init__(self, linking: PhoneSideLinking) -> None:
        self._linking = linking

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        raise NotImplementedError

    async def _confirm_step(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        raise NotImplementedError
