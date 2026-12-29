"""Pedidos ao bot escritos livremente: lista, ajuda, progresso, pausa e afins, sem IA."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

import pytest
from tests.fakes.fake_configuracao import FakeConfiguracao

from tehia.modulos.conversa.app.etapa_comando import COMANDOS_PADRAO, EtapaComando
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.query_command import parse_query
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok, Resultado

LIST_PHRASES = (
    "Mostra todos os itens da lista",
    "Quero que você liste todas as minhas tarefas",
    "mostra minha lista",
    "me mostra as tarefas",
    "ver lista",
    "ver a lista",
    "lista completa",
    "lista tudo",
    "todas as tarefas",
    "minha lista de tarefas",
    "quais são as minhas tarefas?",
    "quais as tarefas de hoje?",
    "o que tem na lista?",
    "o que eu tenho amanhã?",
    "o que falta fazer hoje?",
    "e os outros 6?",
    "quais são os outros?",
    "mostra o resto",
    "ver mais",
    "tem alguma coisa atrasada?",
    "minha agenda",
    "o que tenho pra fazer",
    "o que ficou pendente?",
    "lista por favor",
    "tehia, minhas tarefas",
)

HELP_PHRASES = (
    "Me diga seus comandos",
    "quais são os comandos?",
    "quais comandos você tem?",
    "lista de comandos",
    "ajuda aí",
    "me ajuda",
    "preciso de ajuda",
    "help",
    "o que dá pra fazer aqui?",
    "como eu uso isso?",
    "como marco uma tarefa como feita?",
    "como apago uma tarefa?",
    "quem é você?",
    "você é um robô?",
)

TASK_PHRASES = (
    "mostrar o relatório pro chefe",
    "listar os convidados da festa",
    "ver a lista de material escolar",
    "mandar a lista de compras pra Ana",
    "preciso listar as tarefas da equipe",
    "ajudar minha mãe",
    "pedir ajuda pro Pedro",
    "tirar o lixo",
    "comprar pão amanhã 9h",
    "lista de compras: leite, ovos",
    "mostrar a lista pro João",
    "lista de compras",
    "me ajuda a lembrar de pagar a luz",
    "listar tarefas do projeto X",
    "preciso ver a lista de presença",
    "mandar comandos pro técnico",
    "mostrar tudo pra Ana",
    "ver o resto do filme",
    "arrumar a agenda",
    "comprar agenda",
    "o que tenho que levar na viagem",
    "fazer lista",
    "preciso de ajuda com a mudança",
    "parar de fumar",
    "limpar a casa",
    "apagar as luzes",
    "tirar a lista do mural",
)

PROGRESS_PHRASES = ("meus pontos", "quantos dias seguidos?", "minha sequência", "como estou indo?")
CHALLENGE_PHRASES = ("meu grupo", "como está meu desafio?")
PAUSE_PHRASES = ("como paro os lembretes?", "para de me mandar mensagem")
CLEAR_ALL_PHRASES = ("apaga tudo", "limpa a lista")
COMPLAINT_PHRASES = ("não era isso", "você não me respondeu", "isso não é uma tarefa")

# "mais" e "?" sozinhos ficam de fora de propósito.
NOT_REQUESTS = (*TASK_PHRASES, "", "?", "mais")


@pytest.mark.parametrize("text", LIST_PHRASES)
def test_list_request(text: str) -> None:
    assert parse_query(text) == "listar"


@pytest.mark.parametrize("text", HELP_PHRASES)
def test_help_request(text: str) -> None:
    assert parse_query(text) == "ajuda"


@pytest.mark.parametrize("text", NOT_REQUESTS)
def test_task_or_noise_is_not_a_request(text: str) -> None:
    assert parse_query(text) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        *((t, "progresso") for t in PROGRESS_PHRASES),
        *((t, "desafio") for t in CHALLENGE_PHRASES),
        *((t, "pausar") for t in PAUSE_PHRASES),
        *((t, "clear_all") for t in CLEAR_ALL_PHRASES),
        *((t, "complaint") for t in COMPLAINT_PHRASES),
        ("você não entendeu", "complaint"),
    ],
)
def test_other_requests(text: str, expected: str) -> None:
    assert parse_query(text) == expected


Status = Literal["novo", "em_cadastro", "ativo", "pausado"]


def _message(text: str, forwarded: bool) -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo="msg-teste",
        remetente="destino-teste",
        tipo="texto",
        texto=text,
        encaminhada=forwarded,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _context(status: Status) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=UsuarioId(uuid4()),
            status=status,
            fuso="America/Sao_Paulo",
            destino="destino-teste",
        ),
        agora=datetime(2026, 12, 12, 12, 0, tzinfo=UTC),
        id_entrada="entrada-teste",
        flags={},
    )


async def _decides(status: Status, forwarded: bool) -> bool:
    """Sem fluxos registrados, um comando reconhecido ainda gera decisão ("em breve")."""
    step = EtapaComando(RegistroFluxos(comandos=COMANDOS_PADRAO))
    message = _message("mostra minha lista", forwarded)
    context = _context(status)
    return await step.aplicar(message, None, context) is not None


@pytest.mark.parametrize(
    ("status", "forwarded", "expected"),
    [
        ("ativo", False, True),
        ("ativo", True, False),
        ("novo", False, False),
        ("em_cadastro", False, False),
    ],
)
async def test_only_registered_and_typed(status: Status, forwarded: bool, expected: bool) -> None:
    assert await _decides(status, forwarded) is expected


@dataclass
class _StubFlow:
    """Só responde com o próprio nome, para o teste saber quem foi chamado."""

    nome: str

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok([EnviarTexto(ChaveTexto(self.nome))])

    async def tratar(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return await self.iniciar(entrada, contexto)


_FLOWS = ("apagar", "desfazer", "remover", "pausar", "progresso", "desafio")
_ALL_ON = {"jogo_unico_ativo": "true", "desafios_ativos": "true"}


async def _reply(
    text: str,
    flags: Mapping[str, str] = _ALL_ON,
    state: EstadoConversa | None = None,
    forwarded: bool = False,
) -> list[Acao] | None:
    registry = RegistroFluxos([_StubFlow(n) for n in _FLOWS], comandos=COMANDOS_PADRAO)
    step = EtapaComando(registry, FakeConfiguracao(dict(flags)))
    decision = await step.aplicar(_message(text, forwarded), state, _context("ativo"))
    return None if decision is None else decision.acoes


def _sends(key: str) -> list[Acao]:
    return [EnviarTexto(ChaveTexto(key))]


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("meus pontos", "progresso"),
        ("meu desafio", "desafio"),
        ("para de me mandar mensagem", "pausar"),
        # Nada destrutivo: nem remover, nem apagar, nem desfazer.
        ("apaga tudo", "conversa.limpar_tudo"),
        ("limpa a lista", "conversa.limpar_tudo"),
        ("tira tudo", "conversa.limpar_tudo"),
        ("apagar tudo", "conversa.limpar_tudo"),
        ("não era isso", "conversa.reclamacao"),
    ],
)
async def test_stage_answers_the_request(text: str, key: str) -> None:
    assert await _reply(text) == _sends(key)


@pytest.mark.parametrize("text", ["meus pontos", "meu desafio"])
async def test_request_for_a_feature_turned_off_follows_the_normal_path(text: str) -> None:
    assert await _reply(text, flags={}) is None


@pytest.mark.parametrize("text", ["apaga tudo", "não era isso"])
async def test_forwarded_text_gets_no_reply(text: str) -> None:
    assert await _reply(text, forwarded=True) is None


@pytest.mark.parametrize("text", ["apaga tudo", "não era isso"])
async def test_pending_list_keeps_the_message(text: str) -> None:
    """Com uma lista a confirmar, a frase fala dela: quem responde é a captura."""
    state = EstadoConversa(
        usuario_id=UsuarioId(uuid4()),
        fluxo="captura",
        passo="confirmacao",
        dados={"n": 1},
        expira_em=datetime(2026, 12, 12, 13, 0, tzinfo=UTC),
        atualizado_em=datetime(2026, 12, 12, 12, 0, tzinfo=UTC),
    )
    assert await _reply(text, state=state) is None
