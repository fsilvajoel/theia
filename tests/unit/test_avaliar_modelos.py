"""Script manual contra o modelo real: aqui só com transporte falso, sem rede."""

import json

import httpx
import pytest
from scripts import avaliar_modelos
from tests.integracao.conversa_conjunto import phrases

from tehia.adaptadores.openrouter.cadeia import CADEIA_PADRAO
from tehia.adaptadores.openrouter.ia import LIMITES_POR_MODELO

KEY = "chave-inventada-de-teste"
ENV = {"OPENROUTER_API_KEY": KEY}


def _transport(content: str, bodies: list[dict[str, object]]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    return httpx.MockTransport(handle)


@pytest.mark.parametrize("env", [{}, {"OPENROUTER_API_KEY": "  "}])
def test_refuses_without_key_and_calls_nothing(
    env: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    bodies: list[dict[str, object]] = []
    assert avaliar_modelos.main([], env=env, transport=_transport("{}", bodies)) == 2
    assert bodies == []
    assert "OPENROUTER_API_KEY" in capsys.readouterr().err


def test_every_model_of_the_chain_is_asked_with_its_limits(
    capsys: pytest.CaptureFixture[str],
) -> None:
    bodies: list[dict[str, object]] = []
    content = json.dumps({"tarefas": [], "acoes": [{"tipo": "nada"}]})
    code = avaliar_modelos.main(["--limit", "1"], env=ENV, transport=_transport(content, bodies))
    assert code == 0
    assert {body["model"] for body in bodies} == set(CADEIA_PADRAO)
    for body in bodies:
        model = str(body["model"])
        assert body["max_tokens"] == LIMITES_POR_MODELO[model]["max_tokens"]
        assert body["reasoning"] == LIMITES_POR_MODELO[model]["reasoning"]
    output = capsys.readouterr()
    assert KEY not in output.out + output.err


@pytest.mark.parametrize("content", ["", "{}"])
def test_empty_answer_fails_the_run(content: str, capsys: pytest.CaptureFixture[str]) -> None:
    code = avaliar_modelos.main(["--limit", "1"], env=ENV, transport=_transport(content, []))
    assert code == 1
    output = capsys.readouterr()
    assert "sem resposta útil" in output.out
    assert KEY not in output.out + output.err


def test_only_invented_phrases_from_the_set() -> None:
    known = {
        *phrases.LIST_REQUESTS,
        *phrases.HELP_REQUESTS,
        *phrases.PROGRESS_REQUESTS,
        *phrases.CHALLENGE_REQUESTS,
        *phrases.PAUSE_REQUESTS,
        *phrases.CLEAR_ALL_REQUESTS,
        *phrases.COMPLAINTS,
        *phrases.TASKS,
        *avaliar_modelos.set_messages(),
    }
    assert {p.text for p in (*avaliar_modelos.PARSING, *avaliar_modelos.INTERPRETING)} <= known
