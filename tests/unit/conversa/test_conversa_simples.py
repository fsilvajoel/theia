"""Leitura por código do que a pessoa escreve, sem IA."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from tehia.adaptadores.evolution.normalizador import normalizar
from tehia.shared.conversa.done_command import (
    DoneCommand,
    matching,
    parse_done,
    parse_selection,
)
from tehia.shared.conversa.open_reminders import has_rival_reminder
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import TIPO_MIDIA, Ignorada, MensagemRecebida
from tehia.shared.portas.perguntas import PerguntaAberta


@pytest.mark.parametrize("text", ["já fiz", "Terminei!", "já foi", "feito", "concluí"])
def test_bare_done(text: str) -> None:
    assert parse_done(text) == DoneCommand()


@pytest.mark.parametrize(
    ("text", "numbers"),
    [("fiz 1", (1,)), ("fiz 1 e 3", (1, 3)), ("terminei a 2 e a 3", (2, 3))],
)
def test_done_with_numbers(text: str, numbers: tuple[int, ...]) -> None:
    assert parse_done(text) == DoneCommand(numbers=numbers)


def test_done_with_name() -> None:
    assert parse_done("já fiz o relatório") == DoneCommand(words=("relatorio",))


@pytest.mark.parametrize(
    "text",
    [
        "fiz compras, amanhã preciso pagar a conta",
        "terminei de arrumar tudo e vou dormir",
        "fiz o relatório e o pão",
        "não fiz",
        "preciso fazer o relatório",
        "feito em casa às 10",
    ],
)
def test_sentence_is_not_a_done_notice(text: str) -> None:
    assert parse_done(text) is None


@pytest.mark.parametrize(
    ("text", "numbers"),
    [("1.", (1,)), ("a primeira", (1,)), ("1 e 3", (1, 3)), ("10 pães", ()), ("às 10", ())],
)
def test_selection(text: str, numbers: tuple[int, ...]) -> None:
    assert parse_selection(text) == numbers


def test_name_matches_every_word() -> None:
    tasks = ["Enviar relatório mensal", "Revisar relatórios", "Comprar pão"]
    assert matching(("relatorio",), tasks) == [0, 1]
    assert matching(("relatorio", "mensal"), tasks) == [0]
    assert matching(("pao",), tasks) == [2]
    assert matching(("carro",), tasks) == []


AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _question(flow: str, minutes_ago: int) -> PerguntaAberta:
    created = AGORA - timedelta(minutes=minutes_ago)
    return PerguntaAberta(
        PerguntaId(uuid4()), UsuarioId(uuid4()), flow, ("Fiz",), created, AGORA, None
    )


def test_two_reminders_close_in_time_are_a_doubt() -> None:
    newest, close, old = (_question("lembrete", m) for m in (0, 5, 300))
    targets = {newest.pergunta_id: "a", close.pergunta_id: "b", old.pergunta_id: "c"}
    assert has_rival_reminder(newest, [close], targets)
    assert not has_rival_reminder(newest, [old], targets)
    assert not has_rival_reminder(newest, [close], {**targets, close.pergunta_id: "a"})


@pytest.mark.parametrize(
    ("kind", "is_media"),
    [("imageMessage", True), ("stickerMessage", True), ("reactionMessage", False)],
)
def test_media_reaches_the_conversation(kind: str, is_media: bool) -> None:
    result = normalizar(
        {
            "event": "messages.upsert",
            "data": {
                "key": {"remoteJid": "5511900000000@s.whatsapp.net", "id": "x"},
                "messageType": kind,
                "message": {},
                "messageTimestamp": 1,
            },
        }
    )
    if is_media:
        assert isinstance(result, MensagemRecebida)
        assert (result.tipo, result.texto) == (TIPO_MIDIA, "")
    else:
        assert isinstance(result, Ignorada)
