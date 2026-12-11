from pydantic import SecretStr

from tests.fakes.fake_configuracao import FakeConfiguracao


def test_fake_configuracao_get_set() -> None:
    config = FakeConfiguracao()
    assert config.get("eco_ativo") is None
    config.set("eco_ativo", "true")
    assert config.get("eco_ativo") == "true"


def test_fake_configuracao_get_secret() -> None:
    config = FakeConfiguracao()
    assert config.get_secret("chave") is None
    config.set("chave", "secreto")
    secreto = config.get_secret("chave")
    assert isinstance(secreto, SecretStr)
    assert secreto.get_secret_value() == "secreto"
