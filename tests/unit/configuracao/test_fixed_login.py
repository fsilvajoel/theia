"""Entrada provisória por e-mail e senha: validação e composição sem SMTP."""

from datetime import UTC, datetime
from typing import Final

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from pydantic import ValidationError
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas
from tests.fakes.fake_relogio import FakeRelogio

from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.api import composicao
from tehia.apps.worker.composicao import (
    Compartilhadas,
    EventosEmBuffer,
    IAIndisponivel,
    TranscricaoIndisponivel,
    criar_worker,
)
from tehia.apps.worker.salas_avisos import TASK_NAME
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.settings import Settings

_BASE: Final[dict[str, object]] = {
    "DATABASE_URL": "postgresql+psycopg://tehia:tehia@localhost:5460/nao_usado",
    "EVOLUTION_API_KEY": "x",
    "WEBHOOK_APIKEY": "x",
    "CHAVE_MESTRA": "x",
    "WEB_ATIVA": True,
    "WEB_URL_BASE": "https://tehia.test",
    "WEB_SEGREDO": "s" * 32,
}
_FIXED: Final[dict[str, object]] = {
    "LOGIN_FIXO_EMAIL": "dona@example.com",
    "LOGIN_FIXO_SENHA": "senha-de-teste",
}
_ALL_ROOMS: Final[dict[str, object]] = {"DESAFIOS_ATIVOS": True, "SALAS_ATIVAS": True}
_SMTP: Final[dict[str, object]] = {
    "SMTP_HOST": "smtp.teste",
    "EMAIL_REMETENTE": "oi@example.com",
}


@pytest.fixture(autouse=True)
def _isolated_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    monkeypatch.chdir(tmp_path_factory.mktemp("no_env"))
    for name in (
        "SMTP_HOST",
        "EMAIL_REMETENTE",
        "LOGIN_FIXO_EMAIL",
        "LOGIN_FIXO_SENHA",
        "LOGIN_CONTAS_TESTE",
    ):
        monkeypatch.delenv(name, raising=False)


def _settings(*extra: dict[str, object]) -> Settings:
    values = dict(_BASE)
    for part in extra:
        values |= part
    return Settings.model_validate(values)


def test_fixed_login_waives_smtp_and_hides_the_values() -> None:
    settings = _settings(_FIXED, _ALL_ROOMS)
    assert settings.fixed_login_active
    assert not settings.email_delivery_active
    assert "senha-de-teste" not in repr(settings)
    assert "dona@example.com" not in repr(settings)


@pytest.mark.parametrize(
    "partial",
    [
        {},
        {"LOGIN_FIXO_EMAIL": "dona@example.com"},
        {"LOGIN_FIXO_SENHA": "senha-de-teste"},
        {"LOGIN_FIXO_EMAIL": "  ", "LOGIN_FIXO_SENHA": "senha-de-teste"},
        {"LOGIN_FIXO_EMAIL": "dona@example.com", "LOGIN_FIXO_SENHA": ""},
    ],
)
def test_without_both_values_smtp_is_still_required(partial: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="SMTP_HOST") as error:
        _settings(partial)
    assert "senha-de-teste" not in str(error.value)


def test_a_test_account_also_waives_smtp() -> None:
    settings = _settings({"LOGIN_CONTAS_TESTE": "ana@example.com:senha-de-teste"})
    assert settings.password_login_active
    assert "senha-de-teste" not in repr(settings)


def test_only_invalid_test_accounts_do_not_waive_smtp() -> None:
    with pytest.raises(ValidationError, match="SMTP_HOST") as error:
        _settings({"LOGIN_CONTAS_TESTE": "ana@example.com:curta"})
    assert "curta" not in str(error.value)


def _worker(settings: Settings) -> App:
    clock = FakeRelogio(datetime(2026, 12, 28, 15, tzinfo=UTC))
    shared = Compartilhadas(
        canal=FakeCanal(),
        fila=FilaProcrastinate(settings, app=App(connector=InMemoryConnector())),
        transcricao=TranscricaoIndisponivel(),
        ia=IAIndisponivel(),
        relogio=clock,
        config=FakeConfiguracao(),
        textos=Textos.carregar(),
        extrator=ExtrairTarefas(IAIndisponivel(), FakeConfiguracao(), EventosEmBuffer(), clock),
    )
    return criar_worker(settings, compartilhadas=shared)


@pytest.mark.parametrize(
    "flags",
    [{}, {"DESAFIOS_ATIVOS": True}, _ALL_ROOMS],
    ids=["web", "challenges", "rooms"],
)
def test_api_and_worker_start_without_smtp(flags: dict[str, object]) -> None:
    settings = _settings(_FIXED, flags)
    api = composicao.criar_app(
        settings=settings, fila=FakeFila(), mensagens=FakeMensagensRecebidas()
    )
    assert "/api/entrar/senha" in api.openapi()["paths"]
    assert TASK_NAME not in _worker(settings).tasks


def test_worker_keeps_room_notices_with_smtp() -> None:
    assert TASK_NAME in _worker(_settings(_FIXED, _ALL_ROOMS, _SMTP)).tasks
