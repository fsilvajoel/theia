"""A composição do worker liga a cadeia editável (banco com queda para o padrão)."""

import httpx
import pytest
from pydantic import SecretStr

from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.montagem import criar_ia_openrouter
from tehia.settings import Settings
from tehia.shared.resultado import Ok


def test_ia_montada_usa_cadeia_padrao_com_banco_fora(monkeypatch: pytest.MonkeyPatch) -> None:
    for nome in ("EVOLUTION_API_KEY", "WEBHOOK_APIKEY", "CHAVE_MESTRA"):
        monkeypatch.setenv(nome, "x")
    # Porta 1: conexão recusada na hora; a leitura cai no padrão do código.
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:1/x")
    modelos: list[str] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        import json

        modelos.append(str(json.loads(requisicao.content)["model"]))
        return httpx.Response(
            200, json={"choices": [{"message": {"role": "assistant", "content": "{}"}}]}
        )

    cliente = OpenRouterCliente(SecretStr("k"), transport=httpx.MockTransport(manipular))
    ia = criar_ia_openrouter(Settings(), cliente)

    assert isinstance(ia.completar("p", {}), Ok)
    assert modelos == ["deepseek/deepseek-v4.1-flash"]
