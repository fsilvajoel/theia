"""Testes de validação das variáveis WEB_* e da função web_config."""

import pytest
from pydantic import ValidationError

from tehia.adaptadores.configuracao.web import WebConfig, web_config
from tehia.settings import Settings

SEGREDO = "s" * 32


@pytest.fixture(autouse=True)
def _sem_env_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Muda para um diretório temporário sem .env para não carregar variáveis reais."""
    monkeypatch.chdir(tmp_path_factory.mktemp("sem_env"))


def _web_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in (
        ("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia"),
        ("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!"),
        ("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!"),
        ("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!"),
        ("WEB_ATIVA", "true"),
        ("WEB_URL_BASE", "https://tehia.exemplo.com"),
        ("WEB_SEGREDO", SEGREDO),
        ("SMTP_HOST", "localhost"),
        ("EMAIL_REMETENTE", "tehia@exemplo.com"),
    ):
        monkeypatch.setenv(name, value)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "http://tehia.exemplo.com",
        "tehia.exemplo.com",
        "https://tehia.exemplo.com/x",
        "https://u:p@tehia.exemplo.com",
        "https://tehia.exemplo.com:porta",
    ],
)
def test_web_ativa_recusa_url_insegura(monkeypatch: pytest.MonkeyPatch, url: str) -> None:
    """Com WEB_ATIVA=true, URL insegura é recusada sem vazar o valor na mensagem."""
    _web_env(monkeypatch)
    monkeypatch.setenv("WEB_URL_BASE", url)
    with pytest.raises(ValidationError, match="WEB_URL_BASE") as error:
        Settings()
    assert not url or url not in str(error.value)


@pytest.mark.parametrize(
    ("name", "value"),
    [("WEB_SEGREDO", "curto"), ("SMTP_HOST", ""), ("EMAIL_REMETENTE", "")],
)
def test_web_ativa_recusa_variavel_invalida(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    _web_env(monkeypatch)
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError, match=name) as error:
        Settings()
    assert not value or value not in str(error.value)


def test_desafios_ativos_sem_web_recusa_subir(monkeypatch: pytest.MonkeyPatch) -> None:
    """DESAFIOS_ATIVOS=true exige WEB_ATIVA=true; caso contrário recusa subir."""
    _web_env(monkeypatch)
    monkeypatch.setenv("DESAFIOS_ATIVOS", "true")
    monkeypatch.setenv("WEB_ATIVA", "false")
    with pytest.raises(ValidationError, match="DESAFIOS_ATIVOS"):
        Settings()


def test_web_desligada_aceita_variaveis_vazias(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=false, variáveis WEB_* e SMTP_* vazias são aceitas e não há WebConfig."""
    _web_env(monkeypatch)
    monkeypatch.setenv("WEB_ATIVA", "false")
    for name in ("WEB_URL_BASE", "WEB_SEGREDO", "SMTP_HOST", "EMAIL_REMETENTE"):
        monkeypatch.setenv(name, "")
    settings = Settings()
    assert settings.WEB_ATIVA is False
    assert web_config(settings) is None


def test_web_ativa_completa_devolve_web_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=true e variáveis válidas, web_config devolve WebConfig."""
    _web_env(monkeypatch)
    config = web_config(Settings())
    assert isinstance(config, WebConfig)
    assert config.base_url == "https://tehia.exemplo.com"
    assert config.secret == SEGREDO


def test_salas_vem_desligada(monkeypatch: pytest.MonkeyPatch) -> None:
    _web_env(monkeypatch)
    monkeypatch.delenv("SALAS_ATIVAS", raising=False)
    assert Settings(_env_file=None).SALAS_ATIVAS is False


def test_salas_sem_desafios_recusa_subir(monkeypatch: pytest.MonkeyPatch) -> None:
    _web_env(monkeypatch)
    monkeypatch.setenv("DESAFIOS_ATIVOS", "false")
    monkeypatch.setenv("SALAS_ATIVAS", "true")
    with pytest.raises(ValidationError, match="SALAS_ATIVAS"):
        Settings()


def test_salas_com_desafios_sobe(monkeypatch: pytest.MonkeyPatch) -> None:
    _web_env(monkeypatch)
    monkeypatch.setenv("DESAFIOS_ATIVOS", "true")
    monkeypatch.setenv("SALAS_ATIVAS", "true")
    assert Settings().SALAS_ATIVAS is True
