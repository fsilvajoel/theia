import json

from structlog.testing import capture_logs
from tests.fakes.fake_configuracao import FakeConfiguracao

from tehia.adaptadores.openrouter.cadeia import (
    CADEIA_PADRAO,
    CHAVE_CADEIA,
    ler_cadeia,
    validar_cadeia,
)


def _ler(valor: str | None) -> list[str]:
    cfg = FakeConfiguracao({} if valor is None else {CHAVE_CADEIA: valor})
    return ler_cadeia(cfg)


def test_padrao_do_codigo() -> None:
    assert CADEIA_PADRAO == (
        "deepseek/deepseek-v4.1-flash",
        "openai/gpt-6-luna",
        "z-ai/glm-5.3:free",
    )


def test_valor_valido() -> None:
    assert _ler(json.dumps(["a/b", "c/d:free"])) == ["a/b", "c/d:free"]


def test_ausente_usa_padrao_sem_aviso() -> None:
    with capture_logs() as logs:
        assert _ler(None) == list(CADEIA_PADRAO)
    assert logs == []


def test_invalidos_voltam_ao_padrao_com_aviso_sem_o_valor() -> None:
    casos = [
        "",
        "[",
        "[]",
        '["sembarra"]',
        '["a/b","A/B"]',
        json.dumps([f"a/m{i}" for i in range(6)]),
        '{"a":1}',
        "[1]",
    ]
    for caso in casos:
        with capture_logs() as logs:
            assert _ler(caso) == list(CADEIA_PADRAO)
        [aviso] = logs
        assert aviso["event"] == "ia.cadeia_invalida"
        assert caso not in " ".join(str(v) for v in aviso.values()) or caso == ""


def test_banco_fora_usa_padrao() -> None:
    class Quebrada(FakeConfiguracao):
        def get(self, chave: str) -> str | None:
            raise RuntimeError("fora")

    assert ler_cadeia(Quebrada()) == list(CADEIA_PADRAO)


def test_validar_cadeia() -> None:
    assert validar_cadeia(["x/y"]) == ["x/y"]
    assert validar_cadeia([]) is None
    assert validar_cadeia(["x/y", "X/Y"]) is None
    assert validar_cadeia(["x/y z"]) is None
    assert validar_cadeia([f"a/m{i}" for i in range(5)]) is not None
