"""Contrato das quatro ferramentas: nomes, escopos e saídas sem dado de identificação."""

import re

from tehia.apps.api.muse.contracts import (
    TOOLS,
    CompletionOutput,
    GuildsOutput,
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
