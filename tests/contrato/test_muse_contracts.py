"""Contrato das quatro ferramentas: nomes, escopos e saídas sem dado de identificação."""

import re

from tehia.apps.api.muse.contracts import (
    CHALLENGE_TOOLS,
    CHANGE_TOOLS,
    TOOLS,
    ChallengesOutput,
    CompletionOutput,
    GuildsOutput,
    MarkChallengeOutput,
    NextActionOutput,
    ProgressOutput,
)

FORBIDDEN = re.compile(r"phone|telefone|user|usuario|bateria|battery|nickname|apelido|link|code")


def test_closed_set_with_one_write_tool() -> None:
    assert [tool.name for tool in TOOLS] == [
        "ver_progresso",
        "proxima_acao",
        "registrar_conclusao",
        "ver_guilda",
    ]
    assert [tool.name for tool in TOOLS if not tool.read_only] == ["registrar_conclusao"]


def test_descriptions_make_no_health_claim() -> None:
    for tool in TOOLS:
        assert re.search(r"tdah|saúde|sintoma|remédio|trata", tool.description.lower()) is None


def test_outputs_have_no_identifying_field() -> None:
    for model in (ProgressOutput, NextActionOutput, CompletionOutput, GuildsOutput):
        schema = model.model_json_schema()
        names = set(schema["properties"])
        for nested in schema.get("$defs", {}).values():
            names |= set(nested.get("properties", {}))
        assert not [name for name in names if FORBIDDEN.search(name)]


def test_challenge_tools_are_one_read_and_one_write() -> None:
    assert [(tool.name, tool.read_only) for tool in CHALLENGE_TOOLS] == [
        ("ver_desafios", True),
        ("marcar_desafio", False),
    ]
    for tool in CHALLENGE_TOOLS:
        assert re.search(r"tdah|saúde|sintoma|remédio|trata", tool.description.lower()) is None


def test_challenge_outputs_carry_only_the_allowed_fields() -> None:
    names: set[str] = set()
    for model in (ChallengesOutput, MarkChallengeOutput):
        schema = model.model_json_schema()
        names |= set(schema["properties"])
        for nested in schema.get("$defs", {}).values():
            names |= set(nested.get("properties", {}))
    assert names == {
        "message",
        "challenges",
        "challenge_id",
        "title",
        "situation",
        "day",
        "duration",
        "my_points",
        "marked_today",
        "group_total",
        "group_goal",
        "board",
        "nickname",
        "points",
        "position",
        "is_me",
        "feed",
        "status",
        "options",
        "already_marked",
        "session_url",
    }


def test_change_tools_are_writes_without_health_claim() -> None:
    assert [(tool.name, tool.read_only) for tool in CHANGE_TOOLS] == [
        ("remover_tarefa", False),
        ("remarcar_tarefa", False),
        ("desfazer_alteracao", False),
    ]
    for tool in CHANGE_TOOLS:
        assert re.search(r"tdah|saúde|sintoma|remédio|trata", tool.description.lower()) is None
