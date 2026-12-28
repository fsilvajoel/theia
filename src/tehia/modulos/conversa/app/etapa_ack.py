"""Etapa do roteador que responde a emoji e confirmação solta, sem usar IA."""

import unicodedata
from dataclasses import dataclass
from typing import ClassVar, Final

from tehia.modulos.conversa.app.etapas import Decisao
from tehia.shared.conversa.acoes import ChaveTexto, EnviarTexto, RegistrarEvento, TipoEvento
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import (
    AWAITS_CONFIRMATION,
    ESPERA_NUMERO,
    LISTED,
    PASSIVE,
    EstadoConversa,
)
from tehia.shared.conversa.open_reminders import REMINDER_FLOW
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.perguntas import PerguntasPort

_PALAVRAS_AFIRMATIVAS: Final = frozenset(
    {"ok", "okey", "blz", "beleza", "sim", "show", "certo", "ta", "tudo bem"}
)
_THANKS: Final = frozenset(
    {"valeu", "vlw", "obrigado", "obrigada", "obg", "brigado", "brigada", "muito obrigado"}
    | {"muito obrigada", "ok obrigado", "ok obrigada", "ok valeu"}
)
_EMOJIS_AFIRMATIVOS: Final = frozenset({"\U0001f44d", "\u2705", "\U0001f44c"})  # 👍 ✅ 👌
# Tons de pele, seletor de variação e junção de largura zero: não mudam o emoji.
_MODIFICADORES: Final = frozenset({chr(c) for c in range(0x1F3FB, 0x1F400)} | {"\ufe0f", "\u200d"})


def _sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn")


def _sem_letra_nem_digito(texto: str) -> bool:
    return not any(c.isalnum() for c in texto)


def _afirmativa(texto: str) -> bool:
    """Joinha, check, OK de mão ou palavra de confirmação, sem mais nada."""
    simbolos = [c for c in texto if not c.isspace() and c not in _MODIFICADORES]
    if simbolos and all(c in _EMOJIS_AFIRMATIVOS for c in simbolos):
        return True
    return _normalize(texto) in _PALAVRAS_AFIRMATIVAS


def _normalize(texto: str) -> str:
    """Sem acento, caixa nem pontuação."""
    limpo = "".join(c if c.isalnum() or c.isspace() else " " for c in _sem_acento(texto))
    return " ".join(limpo.split())


_AFIRMATIVO: Final = ChaveTexto("conversa.ack_afirmativo")
_GENERICO: Final = ChaveTexto("conversa.ack_generico")
_PENDENTE: Final = ChaveTexto("conversa.ack_pendente")
_PENDENTE_NUMERO: Final = ChaveTexto("conversa.ack_pendente_numero")
_THANKED: Final = ChaveTexto("conversa.ack_agradecimento")
_REMINDED: Final = ChaveTexto("conversa.ack_lembrete")
_CAPTURE_FLOW: Final = "captura"


def _decisao(motivo: str, chave: ChaveTexto, variaveis: dict[str, str] | None = None) -> Decisao:
    return Decisao(
        etapa="ack",
        acoes=[
            EnviarTexto(chave, variaveis or {}),
            RegistrarEvento(TipoEvento("ack.tratado"), {"motivo": motivo}),
        ],
    )


@dataclass(frozen=True, slots=True)
class EtapaAck:
    """Garante resposta a emoji e a "ok" solto: nunca conclui nada nem chama a IA."""

    nome: ClassVar[str] = "ack"

    perguntas: PerguntasPort

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, MensagemRecebida) or entrada.tipo != "texto":
            return None
        texto = entrada.texto
        if _normalize(texto) in _THANKS:
            return _decisao("d", _THANKED)  # agradecimento nunca cobra resposta
        if not (_sem_letra_nem_digito(texto) or _afirmativa(texto)):
            return None
        pergunta = await self.perguntas.aberta_mais_recente(contexto.usuario.id, contexto.agora)
        # Confirmação de uma captura já encerrada (salva ou abandonada) não é pendência.
        if (
            pergunta is not None
            and pergunta.fluxo == _CAPTURE_FLOW
            and (estado is None or estado.fluxo != _CAPTURE_FLOW)
        ):
            pergunta = None
        # "Sim" vai para o fluxo que pediu confirmação, salvo se houver pergunta mais nova.
        if (
            estado is not None
            and estado.dados.get(AWAITS_CONFIRMATION) is True
            and _normalize(texto) == "sim"
            and (pergunta is None or pergunta.criada_em <= estado.atualizado_em)
        ):
            return None
        listed = estado is not None and estado.dados.get(LISTED) is True
        if estado is not None and estado.dados.get(ESPERA_NUMERO) is True and not listed:
            return _decisao("a", _PENDENTE_NUMERO)
        if pergunta is not None and pergunta.fluxo == REMINDER_FLOW and _afirmativa(texto):
            return _decisao("e", _REMINDED)  # "ok" ao lembrete não conclui nem cobra
        if pergunta is not None:
            opcoes = "\n".join(f"{i}. {o}" for i, o in enumerate(pergunta.opcoes, start=1))
            return _decisao("a", _PENDENTE, {"opcoes": opcoes})
        if estado is not None and estado.dados.get(PASSIVE) is not True and not listed:
            return None  # fluxo ativo espera texto livre: ele mesmo responde
        if _afirmativa(texto):
            return _decisao("b", _AFIRMATIVO)
        return _decisao("c", _GENERICO)
