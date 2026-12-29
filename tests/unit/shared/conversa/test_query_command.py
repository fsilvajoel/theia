"""Pedidos ao bot escritos livremente: ver a lista e pedir ajuda, sem IA."""

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

import pytest

from tehia.modulos.conversa.app.etapa_comando import COMANDOS_PADRAO, EtapaComando
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.query_command import parse_query
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida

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


Status = Literal["novo", "em_cadastro", "ativo", "pausado"]


async def _decides(status: Status, forwarded: bool) -> bool:
    """Sem fluxos registrados, um comando reconhecido ainda gera decisão ("em breve")."""
    step = EtapaComando(RegistroFluxos(comandos=COMANDOS_PADRAO))
    message = MensagemRecebida(
        canal="evolution",
        id_externo="msg-teste",
        remetente="destino-teste",
        tipo="texto",
        texto="mostra minha lista",
        encaminhada=forwarded,
        recebida_em="2026-12-12T12:00:00Z",
    )
    context = Contexto(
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
