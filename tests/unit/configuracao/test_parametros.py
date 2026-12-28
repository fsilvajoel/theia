"""Parâmetros trocáveis pelo administrador: limites, queda para o ambiente e ritmo."""

import json

import httpx
import pytest
from pydantic import SecretStr
from tests.fakes.fake_configuracao import FakeConfiguracao

from tehia.adaptadores.configuracao.parametros import (
    CHAVE_RITMO,
    ConfiguracaoComBanco,
    ler_ritmo,
)
from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.settings import Settings

PADRAO = (1.0, 2.0)
LIMITE = "captura.ia_limite_diario"


def test_database_value_wins_only_inside_the_limits() -> None:
    base = FakeConfiguracao({LIMITE: "20", "jogo_unico_ativo": "false"})
    table = FakeConfiguracao({LIMITE: "5", "jogo_unico_ativo": "true"})
    config = ConfiguracaoComBanco(base, table)
    assert config.get(LIMITE) == "5"
    # Fora da lista fechada, o banco nunca vale.
    assert config.get("jogo_unico_ativo") == "false"
    for bad in ("-1", "999999", "abc", ""):
        table.set(LIMITE, bad)
        assert config.get(LIMITE) == "20"


@pytest.mark.parametrize(
    "bruto",
    [
        "{",
        "[]",
        '{"min_ms": 5, "max_ms": 1}',
        '{"min_ms": -1, "max_ms": 1}',
        '{"min_ms": 0, "max_ms": 30001}',
        '{"min_ms": 0.5, "max_ms": 1}',
    ],
)
def test_invalid_pace_falls_back_to_the_environment(bruto: str) -> None:
    assert ler_ritmo(FakeConfiguracao({CHAVE_RITMO: bruto}), PADRAO) == PADRAO


def test_pace_in_seconds() -> None:
    assert ler_ritmo(FakeConfiguracao(), PADRAO) == PADRAO
    stored = json.dumps({"min_ms": 0, "max_ms": 500})
    assert ler_ritmo(FakeConfiguracao({CHAVE_RITMO: stored}), PADRAO) == (0.0, 0.5)


async def test_client_reads_the_pace_on_every_send() -> None:
    delays: list[int] = []

    def handle(request: httpx.Request) -> httpx.Response:
        delays.append(json.loads(request.content)["delay"])
        return httpx.Response(201, json={"key": {"id": "1"}})

    config = FakeConfiguracao({CHAVE_RITMO: '{"min_ms": 3000, "max_ms": 3000}'})
    settings = Settings.model_validate(
        {
            "DATABASE_URL": "x",
            "EVOLUTION_API_KEY": SecretStr("x"),
            "WEBHOOK_APIKEY": "x",
            "CHAVE_MESTRA": "x",
        }
    )
    client = EvolutionCliente(
        settings,
        transport=httpx.MockTransport(handle),
        atraso=lambda: ler_ritmo(config, PADRAO),
    )
    await client.enviar_texto("x", "oi")
    config.set(CHAVE_RITMO, '{"min_ms": 0, "max_ms": 0}')
    await client.enviar_texto("x", "oi")
    await client.fechar()
    assert delays == [3000, 0]
