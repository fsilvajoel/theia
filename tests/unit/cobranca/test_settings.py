"""A cobrança só sobe completa; o erro nomeia a variável, nunca o valor."""

import pytest
from tests.integracao.web.support import web_settings

COMPLETE: dict[str, object] = {
    "COBRANCA_ATIVA": True,
    "MERCADO_PAGO_TOKEN": "segredo-do-token",
    "MERCADO_PAGO_SEGREDO_AVISO": "segredo-do-aviso",
    "MERCADO_PAGO_URL_AVISO": "https://tehia.test/pagamentos/aviso/mercadopago",
}


def test_complete_configuration_is_accepted() -> None:
    assert web_settings(**COMPLETE).COBRANCA_ATIVA


@pytest.mark.parametrize(
    ("missing", "value", "named"),
    [
        ("DESAFIOS_ATIVOS", False, "DESAFIOS_ATIVOS"),
        ("MERCADO_PAGO_TOKEN", None, "MERCADO_PAGO_TOKEN"),
        ("MERCADO_PAGO_SEGREDO_AVISO", None, "MERCADO_PAGO_SEGREDO_AVISO"),
        ("MERCADO_PAGO_URL_AVISO", " ", "MERCADO_PAGO_URL_AVISO"),
    ],
)
def test_missing_requirement_refuses(missing: str, value: object, named: str) -> None:
    with pytest.raises(ValueError, match=named) as error:
        web_settings(**{**COMPLETE, missing: value})
    assert "segredo-do" not in str(error.value)
