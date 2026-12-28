"""Pedidos e consultas da cobrança nos testes de integração."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from httpx import Response
from sqlalchemy.ext.asyncio import async_sessionmaker

from tehia.apps.worker.charges import Charging, build_charging
from tests.fakes.payments import SIGNED
from tests.integracao.web.support import Person, World, create_challenge

CPF = "12345678909"
NOTICE_PATH = "/pagamentos/aviso/mercadopago"
CONFIGURED: dict[str, object] = {
    "COBRANCA_ATIVA": True,
    "MERCADO_PAGO_TOKEN": "t",
    "MERCADO_PAGO_SEGREDO_AVISO": "s",
    "MERCADO_PAGO_URL_AVISO": "https://tehia.test/pagamentos/aviso/mercadopago",
}


async def clear_charges(world: World) -> None:
    """Sem vínculos, as cobranças de um teste sobrariam para o seguinte."""
    await world.execute("DELETE FROM cobrancas")


async def waiting_challenge(owner: Person) -> str:
    """O primeiro desafio nasce liberado; o segundo aguarda o pagamento."""
    await create_challenge(owner)
    return await create_challenge(owner)


async def create_charge(person: Person, challenge_id: str, document: str = CPF) -> Response:
    return await person.post(f"/desafios/{challenge_id}/cobranca", {"document": document})


async def state(person: Person, challenge_id: str) -> str:
    response = await person.get(f"/desafios/{challenge_id}/cobranca")
    assert response.status_code == 200, response.text
    return str(response.json()["state"])


async def notify(world: World, external_id: str | None, event_id: str | None = None) -> Response:
    body = {"event_id": event_id or uuid4().hex, "external_id": external_id}
    return await world.client().post(NOTICE_PATH, json=body, headers=SIGNED)


async def charge_rows(world: World, challenge_id: str) -> list[str]:
    found = await world.column(
        "SELECT situacao FROM cobrancas WHERE desafio_id = :c ORDER BY criada_em",
        c=challenge_id,
    )
    return [str(status) for status in found]


async def released(world: World, challenge_id: str) -> bool:
    (value,) = await world.column(
        "SELECT liberado_em IS NOT NULL FROM desafios WHERE id = :c", c=challenge_id
    )
    return bool(value)


async def reference(world: World, challenge_id: str) -> str:
    (value,) = await world.column(
        "SELECT id FROM cobrancas WHERE desafio_id = :c ORDER BY criada_em DESC LIMIT 1",
        c=challenge_id,
    )
    return str(value)


@asynccontextmanager
async def charging(world: World) -> AsyncIterator[Charging]:
    """A mesma fiação do worker e do comando, com o relógio do teste."""
    sessions = async_sessionmaker(world.engine, expire_on_commit=False)
    built = build_charging(world.settings, sessions, world.clock)
    assert built is not None
    try:
        yield built
    finally:
        await built.client.aclose()
