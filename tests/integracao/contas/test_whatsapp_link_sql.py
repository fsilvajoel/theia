"""Ligação do WhatsApp no Postgres: só o HMAC no banco, concorrência, travas e APAGAR.

A junção em si é testada em ``tests/integracao/juncao``; aqui o ``AccountMergePort`` é um dublê
que trava as contas como a porta pede e apaga a absorvida.
"""

import asyncio
import json
import os
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Final
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.web.contratos import ConfirmLinkInput, PendingLinkOutput
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.contas.casos_de_uso.whatsapp_link import WhatsappLinking
from tehia.modulos.contas.dominio.whatsapp_link import (
    AccountFacts,
    ConfirmStatus,
    LinkState,
)
from tehia.modulos.contas.infra.whatsapp_link import SqlWhatsappLinkRepository
from tehia.settings import Settings
from tehia.shared.credenciais import digest
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.account_merge import AccountMergePort
from tehia.shared.portas.whatsapp_link import ClaimStatus
from tehia.shared.resultado import Ok

pytestmark = pytest.mark.integracao

NOW: Final = datetime(2026, 12, 28, 12, tzinfo=UTC)
SIGNING_KEY: Final = "segredo-ficticio-da-integracao-de-ligacao"
TTL: Final = timedelta(minutes=10)
WRONG: Final = "ZZZZ9999"


class LockingMerge(AccountMergePort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
        found = await self._session.execute(
            text("SELECT id FROM usuarios WHERE id IN (:a, :b) ORDER BY id FOR UPDATE"),
            {"a": first, "b": second},
        )
        return len(found.all()) == 2

    async def merge(self, survivor_id: UsuarioId, absorbed_id: UsuarioId, now: datetime) -> None:
        await self._session.execute(
            text("DELETE FROM usuarios WHERE id = :user"), {"user": absorbed_id}
        )

    async def detach_phone(self, user_id: UsuarioId) -> bool:
        raise AssertionError("não usado aqui")


def _linking(session: AsyncSession) -> WhatsappLinking:
    return WhatsappLinking(SqlWhatsappLinkRepository(session), LockingMerge(session), SIGNING_KEY)


@dataclass
class Database:
    sessions: async_sessionmaker[AsyncSession]
    users: list[UsuarioId] = field(default_factory=list)

    async def user(
        self, *, phone: bool = False, email: bool = False, registered: bool = True
    ) -> UsuarioId:
        user_id = UsuarioId(uuid4())
        number = f"55{uuid4().int % 10**11:011d}@s.whatsapp.net" if phone else None
        async with self.sessions() as session, session.begin():
            await session.execute(
                text(
                    "INSERT INTO usuarios (id, canal, telefone, status, criado_em, "
                    "consentiu_em) VALUES (:id, :channel, :phone, 'ativo', :now, :consent)"
                ),
                {
                    "id": user_id,
                    "channel": "whatsapp" if phone else "web",
                    "phone": number,
                    "now": NOW,
                    "consent": NOW if registered else None,
                },
            )
            if email:
                await session.execute(
                    text(
                        "INSERT INTO acessos (tipo, identificador, usuario_id, criado_em) "
                        "VALUES ('email', :email, :id, :now)"
                    ),
                    {"email": f"ligar_{user_id.hex}@exemplo.com", "id": user_id, "now": NOW},
                )
        self.users.append(user_id)
        return user_id

    async def code(self, web: UsuarioId) -> str:
        async with self.sessions() as session, session.begin():
            result = await _linking(session).issue(web, NOW)
        assert result.code is not None
        return result.code

    async def claim(self, phone: UsuarioId, code: str, now: datetime = NOW) -> ClaimStatus:
        async with self.sessions() as session, session.begin():
            return await _linking(session).claim(phone, code, now)

    async def answer(self, phone: UsuarioId, accept: bool) -> bool:
        async with self.sessions() as session, session.begin():
            return await _linking(session).answer(phone, accept, NOW)

    async def accepted(self, web: UsuarioId, phone: UsuarioId) -> None:
        assert await self.claim(phone, await self.code(web)) is ClaimStatus.AWAITING_ANSWER
        assert await self.answer(phone, True)

    async def confirm(self, web: UsuarioId) -> ConfirmStatus:
        async with self.sessions() as session, session.begin():
            return await _linking(session).confirm(web, NOW + TTL, NOW)

    async def erase(self, user_id: UsuarioId) -> None:
        async with self.sessions() as session:
            assert await montar_apagar_dados(session)(user_id) == Ok(None)

    async def scalar(self, query: str, **values: object) -> object:
        async with self.sessions() as session:
            return (await session.execute(text(query), values)).scalar_one_or_none()

    async def rows(self, *users: UsuarioId) -> int:
        """Linhas das duas tabelas novas que apontam para alguma dessas pessoas."""
        total = await self.scalar(
            "SELECT (SELECT count(*) FROM whatsapp_link_codes "
            "WHERE user_id = ANY(:users) OR phone_user_id = ANY(:users)) + "
            "(SELECT count(*) FROM whatsapp_link_attempts WHERE user_id = ANY(:users))",
            users=list(users),
        )
        assert isinstance(total, int)
        return total


@pytest.fixture
async def database() -> AsyncIterator[Database]:
    """As gravações são commitadas; no fim, as pessoas do teste são apagadas."""
    url = os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )
    engine = criar_engine(
        Settings(DATABASE_URL=url, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    opened = Database(async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False))
    yield opened
    for user_id in opened.users:
        await opened.erase(user_id)
    await engine.dispose()


async def _blocked[T](work: Coroutine[None, None, T]) -> asyncio.Task[T]:
    task = asyncio.create_task(work)
    done, _ = await asyncio.wait({task}, timeout=0.5)
    assert not done, "deveria estar esperando uma trava"
    return task


async def test_account_facts_never_carry_the_whole_number(database: Database) -> None:
    web = await database.user(email=True, registered=False)
    phone = await database.user(phone=True)
    number = await database.scalar("SELECT telefone FROM usuarios WHERE id = :id", id=phone)
    assert isinstance(number, str)
    async with database.sessions() as session:
        repository = SqlWhatsappLinkRepository(session)
        assert await repository.account(web) == AccountFacts(False, None, True)
        suffix = number.partition("@")[0][-4:]
        assert await repository.account(phone) == AccountFacts(True, suffix, False)
        assert await repository.account(UsuarioId(uuid4())) is None


async def test_the_code_is_nowhere_in_the_database(database: Database) -> None:
    web, phone = await database.user(email=True), await database.user(phone=True)
    code = await database.code(web)

    async def tables_containing(value: str) -> list[str]:
        async with database.sessions() as session:
            names = await session.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            )
            found = []
            for table in names.scalars().all():
                query = text(f'SELECT count(*) FROM "{table}" r WHERE strpos(r::text, :v) > 0')  # noqa: S608 (nomes vindos de pg_tables)
                if (await session.execute(query, {"v": value})).scalar_one():
                    found.append(table)
            return found

    for _ in range(2):
        assert await tables_containing(code) == []
        assert await tables_containing(digest(SIGNING_KEY, f"ligar:{code}")) == [
            "whatsapp_link_codes"
        ]
        await database.claim(phone, code)


async def test_new_code_replaces_the_old_and_resets_the_state(database: Database) -> None:
    web, phone = await database.user(email=True), await database.user(phone=True)
    old = await database.code(web)
    await database.claim(phone, old)
    await database.answer(phone, True)
    new = await database.code(web)
    async with database.sessions() as session:
        link = await SqlWhatsappLinkRepository(session).find(web, NOW)
    assert link is not None
    assert (link.state, link.phone_user_id) == (LinkState.WAITING_CODE, None)
    assert await database.confirm(web) is ConfirmStatus.NOTHING_PENDING
    assert await database.claim(phone, old) is ClaimStatus.INVALID
    assert await database.claim(phone, new) is ClaimStatus.AWAITING_ANSWER


async def test_a_digest_of_another_account_is_not_saved(database: Database) -> None:
    first, second = await database.user(email=True), await database.user(email=True)
    taken = uuid4().hex
    async with database.sessions() as session, session.begin():
        repository = SqlWhatsappLinkRepository(session)
        assert await repository.save_code(first, taken, NOW + TTL)
        assert await repository.save_code(first, taken, NOW + TTL)
        assert not await repository.save_code(second, taken, NOW + TTL)
        assert await repository.find(second, NOW) is None


async def test_expiry_and_single_use(database: Database) -> None:
    web = await database.user(email=True)
    first, second = await database.user(phone=True), await database.user(phone=True)
    code = await database.code(web)
    assert await database.claim(first, code, NOW + TTL) is ClaimStatus.INVALID
    assert await database.claim(first, code) is ClaimStatus.AWAITING_ANSWER
    assert await database.claim(second, code) is ClaimStatus.INVALID


async def test_two_senders_at_once_only_one_takes_the_code(database: Database) -> None:
    web = await database.user(email=True)
    first, second = await database.user(phone=True), await database.user(phone=True)
    code = await database.code(web)
    async with database.sessions() as one, database.sessions() as two:
        assert await _linking(one).claim(first, code, NOW) is ClaimStatus.AWAITING_ANSWER
        racing = await _blocked(_linking(two).claim(second, code, NOW))
        await one.commit()
        assert await asyncio.wait_for(racing, timeout=5) is ClaimStatus.INVALID
        await two.commit()


async def test_a_second_code_from_the_same_number_drops_the_first(database: Database) -> None:
    one, two = await database.user(email=True), await database.user(email=True)
    phone = await database.user(phone=True)
    await database.accepted(one, phone)
    assert await database.claim(phone, await database.code(two)) is ClaimStatus.AWAITING_ANSWER
    assert await database.confirm(one) is ConfirmStatus.NOTHING_PENDING


async def test_five_errors_block_and_the_window_reopens(database: Database) -> None:
    web, phone = await database.user(email=True), await database.user(phone=True)
    code = await database.code(web)
    for _ in range(5):
        assert await database.claim(phone, WRONG) is ClaimStatus.INVALID
    assert await database.claim(phone, code) is ClaimStatus.TOO_MANY_ATTEMPTS
    later = NOW + timedelta(minutes=15)
    assert await database.claim(phone, WRONG, later) is ClaimStatus.INVALID
    assert (
        await database.scalar(
            "SELECT failures FROM whatsapp_link_attempts WHERE user_id = :id", id=phone
        )
        == 1
    )


async def test_simultaneous_guesses_do_not_pass_the_limit_together(database: Database) -> None:
    phone = await database.user(phone=True)
    for _ in range(4):
        await database.claim(phone, WRONG)
    async with database.sessions() as one, database.sessions() as two:
        assert await _linking(one).claim(phone, WRONG, NOW) is ClaimStatus.INVALID
        racing = await _blocked(_linking(two).claim(phone, WRONG, NOW))
        await one.commit()
        assert await asyncio.wait_for(racing, timeout=5) is ClaimStatus.TOO_MANY_ATTEMPTS
        await two.commit()


async def test_number_with_email_is_refused(database: Database) -> None:
    web = await database.user(email=True)
    taken = await database.user(phone=True, email=True)
    code = await database.code(web)
    assert await database.claim(taken, code) is ClaimStatus.ALREADY_LINKED
    assert await database.confirm(web) is ConfirmStatus.NOTHING_PENDING
    assert await database.rows(web) == 0


async def test_only_after_the_yes_the_web_confirms(database: Database) -> None:
    web, phone = await database.user(email=True), await database.user(phone=True)
    await database.claim(phone, await database.code(web))
    assert await database.confirm(web) is ConfirmStatus.NOTHING_PENDING
    assert await database.answer(phone, True)
    assert await database.confirm(web) is ConfirmStatus.LINKED
    assert await database.rows(web, phone) == 0
    assert await database.scalar("SELECT 1 FROM usuarios WHERE id = :id", id=web) is None


async def test_no_from_the_phone_erases_the_code(database: Database) -> None:
    web, phone = await database.user(email=True), await database.user(phone=True)
    await database.claim(phone, await database.code(web))
    assert await database.answer(phone, False)
    assert await database.rows(web, phone) == 0


@pytest.mark.parametrize("erased", ["web", "phone"])
async def test_erasing_waits_for_the_confirmation_without_deadlock(
    database: Database, erased: str
) -> None:
    """Confirmar chega primeiro: o APAGAR espera na conta e não sobra linha."""
    web, phone = await database.user(email=True), await database.user(phone=True)
    await database.accepted(web, phone)
    async with database.sessions() as session:
        assert await _linking(session).confirm(web, NOW + TTL, NOW) is ConfirmStatus.LINKED
        erasing = await _blocked(database.erase(web if erased == "web" else phone))
        await session.commit()
        await asyncio.wait_for(erasing, timeout=5)
    assert await database.rows(web, phone) == 0


@pytest.mark.parametrize("erased", ["web", "phone"])
async def test_confirmation_waits_for_erasing_without_deadlock(
    database: Database, erased: str
) -> None:
    """APAGAR chega primeiro (conta travada, código ainda lá): confirmar espera e desiste."""
    web, phone = await database.user(email=True), await database.user(phone=True)
    await database.accepted(web, phone)
    target = web if erased == "web" else phone
    async with database.sessions() as eraser:
        await eraser.execute(
            text("SELECT 1 FROM usuarios WHERE id = :id FOR UPDATE"), {"id": target}
        )
        confirming = await _blocked(database.confirm(web))
        # A cascata apaga o código: só passa se o confirmar ainda não o travou.
        await asyncio.wait_for(
            eraser.execute(text("DELETE FROM usuarios WHERE id = :id"), {"id": target}), timeout=5
        )
        await eraser.commit()
        assert await asyncio.wait_for(confirming, timeout=5) is ConfirmStatus.NOTHING_PENDING
    assert await database.rows(target) == 0


@pytest.mark.parametrize("step", ["issue", "claim", "answer"])
async def test_every_write_waits_for_the_account_being_erased(
    database: Database, step: str
) -> None:
    """A conta vem antes do código também ao gerar, receber e responder."""
    web, phone = await database.user(email=True), await database.user(phone=True)
    code = await database.code(web)
    if step == "answer":
        await database.claim(phone, code)
    target = web if step == "issue" else phone

    async def act(session: AsyncSession) -> object:
        if step == "issue":
            return (await _linking(session).issue(web, NOW)).code
        if step == "claim":
            return await _linking(session).claim(phone, code, NOW)
        return await _linking(session).answer(phone, True, NOW)

    gone = {"issue": None, "claim": ClaimStatus.INVALID, "answer": False}
    async with database.sessions() as eraser, database.sessions() as other:
        await eraser.execute(
            text("SELECT 1 FROM usuarios WHERE id = :id FOR UPDATE"), {"id": target}
        )
        acting = await _blocked(act(other))
        await asyncio.wait_for(
            eraser.execute(text("DELETE FROM usuarios WHERE id = :id"), {"id": target}), timeout=5
        )
        await eraser.commit()
        assert await asyncio.wait_for(acting, timeout=5) == gone[step]
        await other.commit()
    assert await database.rows(target) == 0


async def test_erasing_removes_the_codes_and_the_errors(database: Database) -> None:
    web, phone = await database.user(email=True), await database.user(phone=True)
    await database.claim(phone, WRONG)
    await database.accepted(web, phone)
    assert await database.rows(web, phone) == 2
    await database.erase(phone)
    assert await database.rows(web, phone) == 0


async def test_the_screen_instant_survives_the_json_round_trip(database: Database) -> None:
    """Microssegundos: o que sai em ``GET`` volta igual e confirma; um a menos, não."""
    web, phone = await database.user(email=True), await database.user(phone=True)
    now = NOW.replace(microsecond=123457)
    async with database.sessions() as session, session.begin():
        linking = _linking(session)
        code = (await linking.issue(web, now)).code
        assert code is not None
        await linking.claim(phone, code, now)
        assert await linking.answer(phone, True, now)
        pending = (await linking.status(web, now)).pending
    assert pending is not None
    sent = PendingLinkOutput(
        state=pending.state,
        expires_at=pending.expires_at,
        phone_suffix=pending.phone_suffix,
        merges_accounts=pending.merges_accounts,
    ).model_dump(mode="json")["expires_at"]
    back = ConfirmLinkInput.model_validate_json(json.dumps({"expires_at": sent})).expires_at
    async with database.sessions() as session, session.begin():
        linking = _linking(session)
        older = back - timedelta(microseconds=1)
        assert await linking.confirm(web, older, now) is ConfirmStatus.CODE_CHANGED
        assert await linking.confirm(web, back, now) is ConfirmStatus.LINKED
