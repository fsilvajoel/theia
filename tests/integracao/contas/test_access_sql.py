"""Link de entrada e sessão no Postgres: concorrência, APAGAR e segredos só em resumo."""

import asyncio
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Final
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.contas.casos_de_uso.access import AccessService
from tehia.modulos.contas.infra.repository import SqlAccessRepository
from tehia.settings import Settings
from tehia.shared.credenciais import digest
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok
from tehia.shared.terms import TERMS_VERSION

pytestmark = pytest.mark.integracao

NOW: Final = datetime(2026, 12, 27, 12, tzinfo=UTC)
SIGNING_KEY: Final = "segredo-ficticio-da-integracao-de-contas"
_COUNTS: Final = {
    "usuarios": "SELECT count(*) FROM usuarios WHERE id = :user",
    "acessos": "SELECT count(*) FROM acessos WHERE usuario_id = :user",
    "links_entrada": "SELECT count(*) FROM links_entrada WHERE email = :email",
    "sessoes_web": "SELECT count(*) FROM sessoes_web WHERE usuario_id = :user",
}


@dataclass
class Database:
    sessions: async_sessionmaker[AsyncSession]
    emails: list[str] = field(default_factory=list)

    def email(self) -> str:
        address = f"acesso_{uuid4().hex[:10]}@exemplo.com"
        self.emails.append(address)
        return address

    async def request_link(self, email: str, now: datetime = NOW) -> str:
        async with self.sessions() as session, session.begin():
            token = await _service(session).request_link(email, now)
        assert token is not None
        return token

    async def confirm(self, token: str) -> str:
        async with self.sessions() as session, session.begin():
            session_token = await _service(session).confirm(token, NOW)
        assert session_token is not None
        return session_token

    async def user_ids(self, email: str) -> list[UsuarioId]:
        async with self.sessions() as session:
            result = await session.execute(
                text("SELECT usuario_id FROM acessos WHERE identificador = :email"),
                {"email": email},
            )
            return [UsuarioId(value) for value in result.scalars()]

    async def counts(self, user_id: UsuarioId, email: str) -> dict[str, int]:
        async with self.sessions() as session:
            return {
                table: int(
                    (
                        await session.execute(text(query), {"user": user_id, "email": email})
                    ).scalar_one()
                )
                for table, query in _COUNTS.items()
            }


def _service(session: AsyncSession) -> AccessService:
    return AccessService(SqlAccessRepository(session), SIGNING_KEY)


@pytest.fixture
async def database() -> AsyncIterator[Database]:
    """As gravações são commitadas; no fim, tudo dos e-mails do teste é apagado."""
    url = os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )
    engine = criar_engine(
        Settings(DATABASE_URL=url, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    opened = Database(async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False))
    yield opened
    for email in opened.emails:
        for user_id in await opened.user_ids(email):
            async with opened.sessions() as session:
                await montar_apagar_dados(session)(user_id)
        async with opened.sessions() as session, session.begin():
            await session.execute(
                text("DELETE FROM links_entrada WHERE email = :email"), {"email": email}
            )
    await engine.dispose()


async def test_two_simultaneous_confirmations_create_one_session(database: Database) -> None:
    """A segunda espera a primeira terminar e então não acha mais o link."""
    email = database.email()
    token = await database.request_link(email)
    async with database.sessions() as first, database.sessions() as second:
        winner = await _service(first).confirm(token, NOW)
        racing = asyncio.create_task(_service(second).confirm(token, NOW))
        done, _ = await asyncio.wait({racing}, timeout=0.5)
        assert not done, "a segunda confirmação não esperou a primeira"
        await first.commit()
        loser = await asyncio.wait_for(racing, timeout=5)
        await second.commit()
    assert winner is not None
    assert loser is None
    (user_id,) = await database.user_ids(email)
    assert (await database.counts(user_id, email))["sessoes_web"] == 1


async def test_two_simultaneous_first_accesses_create_one_user(database: Database) -> None:
    """A trava por e-mail faz o segundo acesso reaproveitar a pessoa criada pelo primeiro."""
    email = database.email()
    async with database.sessions() as first, database.sessions() as second:
        first_id = await SqlAccessRepository(first).find_or_create_user(email, NOW)
        racing = asyncio.create_task(SqlAccessRepository(second).find_or_create_user(email, NOW))
        done, _ = await asyncio.wait({racing}, timeout=0.5)
        assert not done, "o segundo acesso não esperou o primeiro"
        await first.commit()
        second_id = await asyncio.wait_for(racing, timeout=5)
        await second.commit()
    assert first_id == second_id
    assert await database.user_ids(email) == [first_id]


async def test_erasing_removes_access_link_and_sessions_of_that_person_only(
    database: Database,
) -> None:
    """APAGAR limpa ``acessos``, ``links_entrada`` e ``sessoes_web``."""
    erased, kept = database.email(), database.email()
    for email in (erased, kept):
        await database.confirm(await database.request_link(email))
        await database.request_link(email, NOW + timedelta(minutes=2))
    (erased_id,) = await database.user_ids(erased)
    (kept_id,) = await database.user_ids(kept)
    full = dict.fromkeys(_COUNTS, 1)
    assert await database.counts(erased_id, erased) == full

    async with database.sessions() as session:
        assert await montar_apagar_dados(session)(erased_id) == Ok(None)

    assert await database.counts(erased_id, erased) == dict.fromkeys(_COUNTS, 0)
    assert await database.counts(kept_id, kept) == full


async def test_no_table_keeps_a_token_in_clear(database: Database) -> None:
    """Varre todas as tabelas: só o resumo HMAC do link e da sessão aparece."""
    used_link = await database.request_link(database.email())
    session_token = await database.confirm(used_link)
    pending_link = await database.request_link(database.email())

    async with database.sessions() as session:
        tables = list(
            (
                await session.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                )
            ).scalars()
        )

        async def rows_containing(value: str) -> dict[str, int]:
            found: dict[str, int] = {}
            for table in tables:
                query = text(f'SELECT count(*) FROM "{table}" r WHERE strpos(r::text, :v) > 0')  # noqa: S608 (nomes vindos de pg_tables)
                total = int((await session.execute(query, {"v": value})).scalar_one())
                if total:
                    found[table] = total
            return found

        for token in (used_link, session_token, pending_link):
            assert await rows_containing(token) == {}
        assert await rows_containing(digest(SIGNING_KEY, session_token)) == {"sessoes_web": 1}
        assert await rows_containing(digest(SIGNING_KEY, pending_link)) == {"links_entrada": 1}


async def test_web_signup_records_the_terms_version_only_on_the_first_acceptance(
    database: Database,
) -> None:
    email = database.email()
    version = text("SELECT termo_versao FROM usuarios WHERE id = :user")
    async with database.sessions() as session:
        repository = SqlAccessRepository(session)
        user_id = await repository.find_or_create_user(email, NOW)
        await repository.complete_registration(user_id, NOW)
        assert (await session.execute(version, {"user": user_id})).scalar_one() == TERMS_VERSION
        # Quem aceitou antes do registro de versão continua sem ela.
        await session.execute(
            text("UPDATE usuarios SET termo_versao = NULL WHERE id = :user"), {"user": user_id}
        )
        await repository.complete_registration(user_id, NOW)
        assert (await session.execute(version, {"user": user_id})).scalar_one() is None
        await session.commit()
