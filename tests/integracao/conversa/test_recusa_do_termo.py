"""Recusa do termo pelo worker: o número fica gravado e APAGAR o remove."""

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integracao.conversa.test_crise_sem_cadastro import TEXTOS, Pessoa, engine, pessoa

__all__ = ["engine", "pessoa"]  # fixtures reaproveitadas

pytestmark = pytest.mark.integracao


async def test_refusal_keeps_the_number_and_apagar_removes_it(
    pessoa: Pessoa, engine: AsyncEngine
) -> None:
    await pessoa.receber("oi")
    await pessoa.receber("2")

    assert TEXTOS["onboarding.encerrado_sem_consentimento"] in pessoa.textos_para_a_pessoa()
    assert await pessoa.linha() == ("novo", None)

    await pessoa.receber("APAGAR")
    await pessoa.receber("1")

    assert TEXTOS["comandos.apagar.concluido"] in pessoa.textos_para_a_pessoa()
    assert await pessoa.linha() is None
