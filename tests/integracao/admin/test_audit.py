"""Auditoria no Postgres: alteração registrada e limite do segundo fator."""

import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, create_engine, text

from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoSql
from tehia.adaptadores.configuracao.auditoria import (
    FALHAS_POR_DIA,
    FALHAS_POR_JANELA,
    JANELA,
    AuditoriaAdminSql,
    ResultadoMfa,
)

pytestmark = pytest.mark.integracao

KEY = "captura.ia_limite_diario"
NOW = datetime(2027, 1, 2, tzinfo=UTC)


@pytest.fixture
def engine() -> Iterator[Engine]:
    built = create_engine(
        os.environ.get(
            "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        )
    )

    def clean() -> None:
        with built.begin() as connection:
            connection.execute(text("DELETE FROM admin_auditoria"))
            connection.execute(
                text("DELETE FROM configuracao_operacional WHERE chave = :c"), {"c": KEY}
            )

    clean()
    yield built
    clean()
    built.dispose()


def test_every_change_keeps_author_and_both_values(engine: Engine) -> None:
    store, audit = ArmazenamentoSql(engine), AuditoriaAdminSql(engine)
    store.gravar(KEY, "5", autor="dona@example.com")
    store.gravar(KEY, "7", autor="token_api")
    store.remover(KEY, autor="dona@example.com")
    store.remover(KEY, autor="dona@example.com")  # nada a apagar: nada registrado
    assert store.ler(KEY) is None
    assert [(c.autor, c.valor_anterior, c.valor_novo) for c in audit.alteracoes(10)] == [
        ("dona@example.com", "7", None),
        ("token_api", "5", "7"),
        ("dona@example.com", None, "5"),
    ]


def test_failures_block_and_the_last_counter_is_remembered(engine: Engine) -> None:
    audit = AuditoriaAdminSql(engine)
    seen: list[int] = []

    def accept(used: int) -> int:
        seen.append(used)
        return used + 10

    assert audit.tentar_mfa("a", NOW, accept) is ResultadoMfa.OK
    assert audit.tentar_mfa("a", NOW, accept) is ResultadoMfa.OK
    assert seen == [0, 10]
    for _ in range(FALHAS_POR_JANELA):
        assert audit.tentar_mfa("a", NOW, lambda _: None) is ResultadoMfa.INVALIDO
    assert audit.tentar_mfa("a", NOW, accept) is ResultadoMfa.BLOQUEADO
    later = NOW + JANELA + timedelta(seconds=1)
    assert audit.tentar_mfa("a", later, accept) is ResultadoMfa.OK


def test_daily_ceiling(engine: Engine) -> None:
    audit = AuditoriaAdminSql(engine)
    now = NOW
    for index in range(FALHAS_POR_DIA):
        if index % FALHAS_POR_JANELA == 0:
            now += JANELA + timedelta(seconds=1)
        assert audit.tentar_mfa("a", now, lambda _: None) is ResultadoMfa.INVALIDO
    now += JANELA + timedelta(seconds=1)
    assert audit.tentar_mfa("a", now, lambda _: 1) is ResultadoMfa.BLOQUEADO
