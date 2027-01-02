"""A pergunta sobre o resumo do fim do dia no WhatsApp: uma vez só, sem esperar resposta."""

from dataclasses import dataclass
from datetime import datetime

from tehia.shared.conversa.acoes import (
    Acao,
    AlertarOperador,
    ChaveTexto,
    EnviarTexto,
    EsquecerUsuario,
    Pausar,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.resumo import SummaryPreferencePort, summary_active
from tehia.shared.portas.whatsapp_link import PhoneSideLinking

# Momentos em que não se acrescenta assunto: pergunta em aberto, pausa, apagamento, alerta.
_BUSY = (AlertarOperador, EsquecerUsuario, Pausar, Perguntar, SalvarEstado)


def _fits(actions: list[Acao]) -> bool:
    if any(isinstance(action, _BUSY) for action in actions):
        return False
    if any(
        isinstance(action, RegistrarEvento) and action.dados.get("etapa") == "crise"
        for action in actions
    ):
        return False
    replies = [action.chave for action in actions if isinstance(action, EnviarTexto)]
    return bool(replies) and not any(key.startswith("resumo_dia.") for key in replies)


@dataclass(frozen=True, slots=True)
class SummaryQuestion:
    preference: SummaryPreferencePort
    config: LeituraConfiguracaoPort
    linking: PhoneSideLinking | None = None

    async def claim(self, user_id: UsuarioId, now: datetime) -> list[Acao]:
        """A pergunta, se ainda couber; marca como feita na transação em curso."""
        if not summary_active(self.config):
            return []
        # Código esperando confirmação: a conta da web pode já ter respondido, e a junção traz isso.
        if self.linking is not None and await self.linking.has_pending_link(user_id, now):
            return []
        if not await self.preference.claim_question(user_id, now):
            return []
        at = (await self.preference.choice(user_id)).at
        return [EnviarTexto(ChaveTexto("resumo_dia.pergunta"), {"hora": f"{at:%H:%M}"})]

    async def after_reply(
        self, entrada: Entrada, actions: list[Acao], contexto: Contexto
    ) -> list[Acao]:
        """Linha extra depois da resposta a quem já é cadastrado."""
        if not isinstance(entrada, MensagemRecebida | RespostaOpcao):
            return actions
        if contexto.usuario.status != "ativo" or not _fits(actions):
            return actions
        return [*actions, *await self.claim(contexto.usuario.id, contexto.agora)]
