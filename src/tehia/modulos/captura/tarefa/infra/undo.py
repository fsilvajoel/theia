"""Diário do "desfaz" no Postgres: um registro por pessoa."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.captura.tarefa.infra.modelo import UndoRecordModel
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.task_actions import (
    ActionEntry,
    ActionKind,
    UndoJournalPort,
    UndoRecord,
)


def _pack(entry: ActionEntry) -> dict[str, str | int | None]:
    return {
        "tipo": entry.kind.value,
        "tarefa": str(entry.task_id),
        "quando": None if entry.previous_due is None else entry.previous_due.isoformat(),
        "toque": entry.previous_touch,
    }


def _unpack(raw: dict[str, str | int | None]) -> ActionEntry:
    due, touch = raw.get("quando"), raw.get("toque")
    return ActionEntry(
        kind=ActionKind(str(raw["tipo"])),
        task_id=UUID(str(raw["tarefa"])),
        previous_due=datetime.fromisoformat(due) if isinstance(due, str) else None,
        previous_touch=touch if isinstance(touch, int) else None,
    )


class UndoJournalSQL(UndoJournalPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, user_id: UsuarioId, record: UndoRecord) -> None:
        values = {
            "entradas": [_pack(entry) for entry in record.entries],
            "criada_em": record.created_at,
            "expira_em": record.expires_at,
        }
        await self._session.execute(
            insert(UndoRecordModel)
            .values(usuario_id=user_id, **values)
            .on_conflict_do_update(index_elements=[UndoRecordModel.usuario_id], set_=values)
        )

    async def get(self, user_id: UsuarioId, now: datetime) -> UndoRecord | None:
        # Só colunas: o objeto da sessão ficaria velho depois do upsert.
        result = await self._session.execute(
            select(
                UndoRecordModel.entradas, UndoRecordModel.criada_em, UndoRecordModel.expira_em
            ).where(UndoRecordModel.usuario_id == user_id, UndoRecordModel.expira_em > now)
        )
        row = result.one_or_none()
        if row is None:
            return None
        return UndoRecord(tuple(_unpack(raw) for raw in row.entradas), row.criada_em, row.expira_em)

    async def clear(self, user_id: UsuarioId) -> None:
        await self._session.execute(
            delete(UndoRecordModel).where(UndoRecordModel.usuario_id == user_id)
        )
