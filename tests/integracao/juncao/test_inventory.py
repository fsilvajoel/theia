"""Toda coluna que aponta para uma pessoa tem regra de junção."""

from typing import Final

import pytest
from sqlalchemy import TextClause, text
from sqlalchemy.ext.asyncio import create_async_engine

from tehia.adaptadores.banco.account_merge_rules import MERGE_RULES, NOT_A_PERSON
from tests.integracao.web.support import URL

pytestmark = pytest.mark.integracao

# Toda coluna ``uuid`` e, de qualquer tipo, as com nome de pessoa. Visões ficam de fora.
_CANDIDATES: Final = text(
    """
    SELECT c.table_name, c.column_name
      FROM information_schema.columns c
      JOIN information_schema.tables t USING (table_schema, table_name)
     WHERE c.table_schema = 'public' AND t.table_type = 'BASE TABLE'
       AND (c.data_type = 'uuid'
            OR c.column_name ~ '(usuario|user|dono|criador|convidad|convidante)'
            OR c.column_name ~ '(owner|member|pessoa|person|remetente|telefone|phone)')
    """
)
_ALL_COLUMNS: Final = text(
    "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public'"
)


async def _columns(query: TextClause) -> set[tuple[str, str]]:
    engine = create_async_engine(URL)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(query)
            return {(row.table_name, row.column_name) for row in result}
    finally:
        await engine.dispose()


async def test_every_person_column_has_a_merge_rule() -> None:
    missing = await _columns(_CANDIDATES) - set(MERGE_RULES) - NOT_A_PERSON

    assert not missing, f"sem regra de junção: {sorted(missing)}"


async def test_declared_columns_exist() -> None:
    stale = (set(MERGE_RULES) | NOT_A_PERSON) - await _columns(_ALL_COLUMNS)

    assert not stale, f"declaradas e inexistentes: {sorted(stale)}"


def test_a_column_has_one_classification() -> None:
    assert not set(MERGE_RULES) & NOT_A_PERSON
