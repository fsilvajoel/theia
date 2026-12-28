"""SQL das cobranças. Só lê e grava ``cobrancas`` e ``avisos_pagamento``."""

from datetime import datetime
from typing import Final
from uuid import UUID

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.cobranca.dominio.charge import Charge, ChargeId, ChargeStatus
from tehia.modulos.cobranca.providers.repository import ChargeRepository
from tehia.shared.ids import UsuarioId

_SELECT: Final = (
    "SELECT id, desafio_id, usuario_id, provedor, id_externo, valor_centavos, situacao, "
    "expira_em, criada_em, paga_em, estornada_em, liberou_desafio FROM cobrancas"
)


def _charge(row: RowMapping) -> Charge:
    return Charge(
        id=ChargeId(row["id"]),
        challenge_id=row["desafio_id"],
        user_id=None if row["usuario_id"] is None else UsuarioId(row["usuario_id"]),
        provider=row["provedor"],
        external_id=row["id_externo"],
        amount_cents=row["valor_centavos"],
        status=ChargeStatus(row["situacao"]),
        expires_at=row["expira_em"],
        created_at=row["criada_em"],
        paid_at=row["paga_em"],
        refunded_at=row["estornada_em"],
        released_challenge=row["liberou_desafio"],
    )


class SqlChargeRepository(ChargeRepository):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _list(self, tail: str, params: dict[str, object]) -> list[Charge]:
        result = await self._session.execute(text(f"{_SELECT} {tail}"), params)
        return [_charge(row) for row in result.mappings()]

    async def add(self, charge: Charge) -> bool:
        result = await self._session.execute(
            text(
                "INSERT INTO cobrancas (id, desafio_id, usuario_id, provedor, valor_centavos, "
                "situacao, expira_em, criada_em) VALUES (:id, :challenge, :user, :provider, "
                ":amount, :status, :expires, :created) "
                "ON CONFLICT DO NOTHING RETURNING id"
            ),
            {
                "id": charge.id,
                "challenge": charge.challenge_id,
                "user": charge.user_id,
                "provider": charge.provider,
                "amount": charge.amount_cents,
                "status": charge.status.value,
                "expires": charge.expires_at,
                "created": charge.created_at,
            },
        )
        return result.scalar_one_or_none() is not None

    async def get(self, charge_id: ChargeId, *, lock: bool = False) -> Charge | None:
        suffix = " FOR UPDATE" if lock else ""
        found = await self._list(f"WHERE id = :id{suffix}", {"id": charge_id})
        return found[0] if found else None

    async def open_for(self, challenge_id: UUID, *, lock: bool = False) -> Charge | None:
        suffix = " FOR UPDATE" if lock else ""
        found = await self._list(
            f"WHERE desafio_id = :challenge AND situacao = 'criada'{suffix}",
            {"challenge": challenge_id},
        )
        return found[0] if found else None

    async def of_challenge(self, challenge_id: UUID) -> list[Charge]:
        return await self._list(
            "WHERE desafio_id = :challenge ORDER BY criada_em DESC, id",
            {"challenge": challenge_id},
        )

    async def open_charges(self) -> list[Charge]:
        return await self._list("WHERE situacao = 'criada' ORDER BY criada_em, id", {})

    async def pending_review(self) -> list[Charge]:
        return await self._list(
            "WHERE situacao IN ('divergente', 'a_devolver') ORDER BY criada_em, id", {}
        )

    async def pending_refunds(self) -> list[Charge]:
        return await self._list(
            "WHERE estorno_pedido_em IS NOT NULL AND situacao <> 'estornada' "
            "ORDER BY estorno_pedido_em, id",
            {},
        )

    async def set_refund_requested(self, charge_id: ChargeId, at: datetime | None) -> None:
        await self._session.execute(
            text("UPDATE cobrancas SET estorno_pedido_em = :at WHERE id = :id"),
            {"id": charge_id, "at": at},
        )

    async def save(self, charge: Charge) -> None:
        await self._session.execute(
            text(
                "UPDATE cobrancas SET situacao = :status, id_externo = :external, "
                "paga_em = :paid, estornada_em = :refunded, liberou_desafio = :released "
                "WHERE id = :id"
            ),
            {
                "id": charge.id,
                "status": charge.status.value,
                "external": charge.external_id,
                "paid": charge.paid_at,
                "refunded": charge.refunded_at,
                "released": charge.released_challenge,
            },
        )

    async def discard(self, charge_id: ChargeId) -> None:
        await self._session.execute(
            text(
                "UPDATE cobrancas SET situacao = 'vencida' "
                "WHERE id = :id AND situacao = 'criada' AND id_externo IS NULL"
            ),
            {"id": charge_id},
        )

    async def record_notice(
        self, provider: str, event_id: str, charge_id: ChargeId, now: datetime
    ) -> None:
        await self._session.execute(
            text(
                "INSERT INTO avisos_pagamento (provedor, id_evento, cobranca_id, recebido_em) "
                "VALUES (:provider, :event, :charge, :now) ON CONFLICT DO NOTHING"
            ),
            {"provider": provider, "event": event_id, "charge": charge_id, "now": now},
        )
