"""Saudação, "deixa pra lá" e troca de assunto: resolvidos por código, sem prender a pessoa."""

from dataclasses import dataclass
from typing import ClassVar, Final

from tehia.modulos.conversa.app.etapas import ConfiguracaoPort, Decisao, _iniciar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import (
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.done_command import (
    fold,
    matching,
    name_words,
    parse_done,
    parse_selection,
)
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import LISTED, PASSIVE, EstadoConversa
from tehia.shared.portas.canal import MensagemRecebida

_GREETINGS: Final = frozenset(
    {"oi", "oie", "ola", "opa", "bom dia", "boa tarde", "boa noite", "e ai", "eai"}
)
_GREETING_TAILS: Final = ("", " tehia", " tudo bem", " tudo bom")
GIVE_UP: Final = frozenset(
    {
        "cancela",
        "cancelar",
        "cancela isso",
        "deixa",
        "deixa pra la",
        "deixa para la",
        "deixa quieto",
        "esquece",
        "esquece isso",
        "para la",
        "nao precisa",
    }
)
# Negativas que só desistem da lista (depois de "fiz"): em meta, "não" é resposta.
_LIST_GIVE_UP: Final = frozenset({"nao", "nenhuma", "nenhum", "nada", "nao quero"})
# Fluxos de que se sai falando; cadastro, apagar e ligar têm confirmação própria.
_LEAVABLE: Final = frozenset({"captura", "concluir", "remover", "peso", "meta"})
# Estes já respondem a "cancelar" com o texto deles.
_OWN_CANCEL: Final = frozenset({"concluir", "remover", "peso"})
_UNDO_FLOW: Final = "desfazer"
# Logo depois de anotar, sem nada em aberto, estas desfazem (o fluxo confere se é recente).
_CANCEL_LAST: Final = frozenset(
    {"cancela", "cancelar", "cancela isso", "deixa pra la", "deixa para la", "esquece isso"}
)
_DONE_FLOW: Final = "concluir"
_LIST_STEPS: Final = frozenset({"concluir", "remover"})
_NEW_SUBJECT_WORDS: Final = 3
_LEFT = ChaveTexto("conversa.deixado")
_HELLO = ChaveTexto("captura.sem_tarefa")


def is_greeting(text: str) -> bool:
    plain = " ".join(fold(text.replace(",", " ")).split())
    return any(plain == g + tail for g in _GREETINGS for tail in _GREETING_TAILS)


def is_idle(state: EstadoConversa | None) -> bool:
    """Nada esperando resposta: sem estado ou só à espera de uma primeira tarefa."""
    if state is None or state.dados.get(PASSIVE) is True:
        return True
    return state.fluxo == "captura" and "n" not in state.dados


def left_the_list(entrada: MensagemRecebida, state: EstadoConversa) -> bool:
    """Com a lista na tela, a mensagem não escolhe item nenhum: é outro assunto."""
    if entrada.encaminhada:
        return True
    text = entrada.texto
    if parse_done(text) is not None or parse_selection(text):
        return False
    total = state.dados.get("n")
    descriptions = [
        str(state.dados.get(f"t{i}_d")) for i in range(total if isinstance(total, int) else 0)
    ]
    if matching(name_words(text), descriptions):
        return False
    if fold(text) == "cancelar":
        return False
    # Depois de LISTA nada foi perguntado: qualquer outra coisa é assunto novo.
    return state.dados.get(LISTED) is True or len(text.split()) >= _NEW_SUBJECT_WORDS


@dataclass(frozen=True, slots=True)
class EtapaPapo:
    nome: ClassVar[str] = "papo"

    registro: RegistroFluxos
    config: ConfiguracaoPort

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, MensagemRecebida) or entrada.tipo == "midia":
            return None
        if contexto.usuario.status in ("novo", "em_cadastro"):
            return None
        if is_greeting(entrada.texto) and is_idle(estado):
            return Decisao(etapa=self.nome, acoes=[EnviarTexto(_HELLO), LimparEstado()])
        phrase = fold(entrada.texto)
        undo = self.registro.obter(_UNDO_FLOW)
        if phrase in _CANCEL_LAST and is_idle(estado) and undo is not None:
            return await _iniciar(undo, entrada, contexto, self.nome, _UNDO_FLOW)
        if estado is None or estado.dados.get(PASSIVE) is True:
            return None
        desiste = (
            phrase in GIVE_UP
            and estado.fluxo in _LEAVABLE
            and not (phrase == "cancelar" and estado.fluxo in _OWN_CANCEL)
        ) or (phrase in _LIST_GIVE_UP and estado.fluxo in _LIST_STEPS)
        if desiste:
            return Decisao(
                etapa=self.nome,
                acoes=[
                    EnviarTexto(_LEFT),
                    LimparEstado(),
                    RegistrarEvento(TipoEvento("conversa.desistiu"), {"fluxo": estado.fluxo}),
                ],
            )
        # Vem depois dos comandos: aqui só chega o que não é comando.
        if estado.fluxo in _LIST_STEPS and left_the_list(entrada, estado):
            name = self.config.get("fluxo_padrao") or "captura"
            flow = self.registro.obter(name)
            if flow is None:
                return None
            return await _iniciar(flow, entrada, contexto, self.nome, name)
        return None
