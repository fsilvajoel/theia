"""Atraso de digitação das respostas do WhatsApp: padrão curto e configurável."""

from collections.abc import Callable

import pytest
from pydantic import ValidationError

from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoSql
from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.apps.worker import composicao
from tehia.settings import Settings


def _settings(**changes: float) -> Settings:
    return Settings.model_validate(
        {
            "DATABASE_URL": "postgresql+psycopg://localhost:5432/tehia",
            "EVOLUTION_API_KEY": "chave-evolution-teste",
            "WEBHOOK_APIKEY": "chave-webhook-teste",
            "CHAVE_MESTRA": "chave-mestra-teste",
            **changes,
        }
    )


def test_default_delay_is_between_one_and_two_seconds() -> None:
    assert _settings().typing_delay == (1.0, 2.0)


def test_delay_range_is_configurable() -> None:
    settings = _settings(ATRASO_DIGITACAO_MIN_SEGUNDOS=0.5, ATRASO_DIGITACAO_MAX_SEGUNDOS=1.5)

    assert settings.typing_delay == (0.5, 1.5)


@pytest.mark.parametrize(
    ("minimum", "maximum"),
    [(2.0, 1.0), (-1.0, 2.0), (1.0, 31.0)],
)
def test_invalid_delay_range_is_refused(minimum: float, maximum: float) -> None:
    with pytest.raises(ValidationError, match="ATRASO_DIGITACAO"):
        _settings(ATRASO_DIGITACAO_MIN_SEGUNDOS=minimum, ATRASO_DIGITACAO_MAX_SEGUNDOS=maximum)


def test_worker_channel_uses_the_configured_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    received: list[Callable[[], tuple[float, float]]] = []

    class SpyChannel(EvolutionCliente):
        def __init__(self, settings: Settings, atraso: Callable[[], tuple[float, float]]) -> None:
            received.append(atraso)
            super().__init__(settings, atraso=atraso)

    monkeypatch.setattr(composicao, "EvolutionCliente", SpyChannel)
    # Sem valor no banco, vale o das variáveis de ambiente.
    monkeypatch.setattr(ArmazenamentoSql, "ler", lambda _self, _key: None)

    composicao.criar_compartilhadas(
        _settings(ATRASO_DIGITACAO_MIN_SEGUNDOS=0.8, ATRASO_DIGITACAO_MAX_SEGUNDOS=1.2)
    )

    assert [delay() for delay in received] == [(0.8, 1.2)]
