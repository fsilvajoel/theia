"""Pendências de apagamento da cópia do canal (tabela ``apagamentos_canal``).

O APAGAR só registra a pendência, na própria transação: não depende do banco da
ferramenta do canal estar no ar. O worker executa e remove a linha.
"""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados

_CHANNEL = "evolution"


class ApagadorCopiasCanalSQL(ApagadorDadosPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def apagar(self, titular: TitularDados) -> None:
        if titular.canal != _CHANNEL or titular.telefone is None:
            return
        await self._session.execute(
            text("INSERT INTO apagamentos_canal (telefone) VALUES (:phone)"),
            {"phone": titular.telefone},
        )


@dataclass(frozen=True, slots=True)
class PendingErasure:
    id: UUID
    phone: str = field(repr=False)
    requested_at: datetime


class SqlPendingErasures:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def due(self, requested_until: datetime, limit: int = 100) -> list[PendingErasure]:
        async with self._engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT id, telefone, solicitado_em FROM apagamentos_canal "
                    "WHERE solicitado_em <= :until ORDER BY solicitado_em LIMIT :limit"
                ),
                {"until": requested_until, "limit": limit},
            )
            return [PendingErasure(row.id, row.telefone, row.solicitado_em) for row in result.all()]

    async def conclude(self, erasure_id: UUID) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                text("DELETE FROM apagamentos_canal WHERE id = :id"), {"id": erasure_id}
            )
