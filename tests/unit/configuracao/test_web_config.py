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
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEB_ATIVA", "true")
    monkeypatch.setenv("WEB_URL_BASE", url)
    monkeypatch.setenv("WEB_SEGREDO", SEGREDO)
    with pytest.raises(ValidationError, match="WEB_URL_BASE") as error:
        Settings()
    assert not url or url not in str(error.value)


def test_web_ativa_recusa_segredo_curto(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=true, segredo com menos de 32 caracteres é recusado."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEB_ATIVA", "true")
    monkeypatch.setenv("WEB_URL_BASE", "https://tehia.exemplo.com")
    monkeypatch.setenv("WEB_SEGREDO", "curto")
    with pytest.raises(ValidationError, match="WEB_SEGREDO") as error:
        Settings()
    assert "curto" not in str(error.value)


def test_web_ativa_recusa_smtp_host_vazio(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=true, SMTP_HOST vazio é recusado."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEB_ATIVA", "true")
    monkeypatch.setenv("WEB_URL_BASE", "https://tehia.exemplo.com")
    monkeypatch.setenv("WEB_SEGREDO", SEGREDO)
    monkeypatch.setenv("SMTP_HOST", "")
    with pytest.raises(ValidationError, match="SMTP_HOST"):
        Settings()


def test_web_ativa_recusa_email_remetente_vazio(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=true, EMAIL_REMETENTE vazio é recusado."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEB_ATIVA", "true")
    monkeypatch.setenv("WEB_URL_BASE", "https://tehia.exemplo.com")
    monkeypatch.setenv("WEB_SEGREDO", SEGREDO)
    monkeypatch.setenv("SMTP_HOST", "localhost")
    monkeypatch.setenv("EMAIL_REMETENTE", "")
    with pytest.raises(ValidationError, match="EMAIL_REMETENTE"):
        Settings()


def test_desafios_ativos_sem_web_recusa_subir(monkeypatch: pytest.MonkeyPatch) -> None:
    """DESAFIOS_ATIVOS=true exige WEB_ATIVA=true; caso contrário recusa subir."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("DESAFIOS_ATIVOS", "true")
    monkeypatch.setenv("WEB_ATIVA", "false")
    with pytest.raises(ValidationError, match="DESAFIOS_ATIVOS"):
        Settings()


def test_web_desligada_aceita_variaveis_vazias(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=false, variáveis WEB_* e SMTP_* vazias são aceitas."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEB_ATIVA", "false")
    monkeypatch.setenv("WEB_URL_BASE", "")
    monkeypatch.setenv("WEB_SEGREDO", "")
    monkeypatch.setenv("SMTP_HOST", "")
    monkeypatch.setenv("EMAIL_REMETENTE", "")
    settings = Settings()
    assert settings.WEB_ATIVA is False


def test_web_desligada_web_config_devolve_none(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=false, web_config devolve None."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEB_ATIVA", "false")
    assert web_config(Settings()) is None


def test_web_ativa_completa_devolve_web_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Com WEB_ATIVA=true e variáveis válidas, web_config devolve WebConfig."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost:5432/tehia")
    monkeypatch.setenv("EVOLUTION_API_KEY", "chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEBHOOK_APIKEY", "outra-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("CHAVE_MESTRA", "terceira-chave-de-teste-com-trinta-e-dois!")
    monkeypatch.setenv("WEB_ATIVA", "true")
    monkeypatch.setenv("WEB_URL_BASE", "https://tehia.exemplo.com")
    monkeypatch.setenv("WEB_SEGREDO", SEGREDO)
    monkeypatch.setenv("SMTP_HOST", "localhost")
    monkeypatch.setenv("EMAIL_REMETENTE", "tehia@exemplo.com")
    config = web_config(Settings())
    assert isinstance(config, WebConfig)
    assert config.base_url == "https://tehia.exemplo.com"
    assert config.secret == SEGREDO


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
