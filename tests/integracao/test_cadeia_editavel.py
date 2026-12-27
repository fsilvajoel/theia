"""Cadeia editável no Postgres: PUT e leitura pelo adaptador em até o TTL, sem reinício."""

import os
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text

from tehia.adaptadores.configuracao.adaptador import ConfiguracaoTabela
from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoSql
from tehia.adaptadores.openrouter.cadeia import CADEIA_PADRAO, CHAVE_CADEIA, ler_cadeia
from tehia.adaptadores.openrouter.estado import ArmazenamentoEstadoSql, RegistroEstadoModelos

pytestmark = pytest.mark.integracao


@pytest.fixture
def engine() -> Iterator[Engine]:
    eng = create_engine(
        os.environ.get(
            "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        )
    )
    with eng.begin() as conexao:
        conexao.execute(
            text("DELETE FROM configuracao_operacional WHERE chave = :c"), {"c": CHAVE_CADEIA}
        )
        conexao.execute(text("DELETE FROM ia_estado_modelo"))
    yield eng
    with eng.begin() as conexao:
        conexao.execute(
            text("DELETE FROM configuracao_operacional WHERE chave = :c"), {"c": CHAVE_CADEIA}
        )
        conexao.execute(text("DELETE FROM ia_estado_modelo"))
    eng.dispose()


class _Settings:
    pass


def test_edicao_vale_depois_do_ttl_sem_reiniciar(engine: Engine) -> None:
    agora = [0.0]
    leitor = ConfiguracaoTabela(
        _Settings(), ArmazenamentoSql(engine), ttl=45.0, relogio=lambda: agora[0]
    )
    assert ler_cadeia(leitor) == list(CADEIA_PADRAO)

    # Outro processo (a API) grava; o leitor só enxerga depois do TTL.
    ConfiguracaoTabela(_Settings(), ArmazenamentoSql(engine)).set(CHAVE_CADEIA, '["c/um","a/dois"]')
    agora[0] = 44.0
    assert ler_cadeia(leitor) == list(CADEIA_PADRAO)
    agora[0] = 46.0
    assert ler_cadeia(leitor) == ["c/um", "a/dois"]


def test_estado_por_modelo_vai_ao_banco(engine: Engine) -> None:
    armazenamento = ArmazenamentoEstadoSql(engine)
    registro = RegistroEstadoModelos(armazenamento)
    registro.erro("a/um", "http_402")
    registro.sucesso("b/dois")
    por_modelo = {e.modelo: e for e in armazenamento.listar()}
    assert por_modelo["a/um"].ultimo_erro_codigo == "http_402"
    assert por_modelo["a/um"].ultimo_sucesso_em is None
    assert por_modelo["b/dois"].ultimo_sucesso_em is not None
