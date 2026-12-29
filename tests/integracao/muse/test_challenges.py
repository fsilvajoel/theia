"""Ferramentas de desafio do Muse sobre o Postgres: regras da web e o que sai para o Muse."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.apps.api.composicao import criar_app
from tehia.apps.api.muse.challenges import SqlMuseChallenges
from tehia.apps.api.muse.contracts import (
    ChallengesOutput,
    MarkChallengeOutput,
    MarkChallengeStatus,
    MuseUser,
)
from tehia.apps.api.muse.gamification import SqlGamification
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.modulos.muse.dominio.credentials import CONSENT_VERSION
from tehia.modulos.muse.infra.repository import sql_repository_scope
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.integracao.desafios.support import (
    NOW,
    TODAY,
    ZONE,
    add_challenge,
    add_person,
    open_engine,
)
from tests.integracao.muse.test_end_to_end import (
    BASE,
    REDIRECT_URI,
    SECRET,
    Tokens,
    connect,
    issue_link_code,
)
from tests.integracao.web.support import URL

pytestmark = pytest.mark.integracao

MARKER = "MARCADOR-PRIVADO-7731"
TASK_TIME = NOW.replace(hour=13, minute=47)


@dataclass
class World:
    engine: AsyncEngine
    clock: FakeRelogio

    @property
    def tools(self) -> SqlMuseChallenges:
        return SqlMuseChallenges(self.engine, self.clock, Textos.carregar(), "s" * 32)

    async def person(self, nickname: str) -> MuseUser:
        async with AsyncSession(self.engine) as session, session.begin():
            user_id = await add_person(session)
            await session.execute(
                text(
                    "INSERT INTO apelidos (usuario_id, apelido, criado_em) "
                    "VALUES (:id, :nickname, :now)"
                ),
                {"id": user_id, "nickname": nickname, "now": NOW},
            )
        return MuseUser(user_id, ZONE)

    async def challenge(self, *people: MuseUser, joined: datetime = NOW) -> ChallengeId:
        async with AsyncSession(self.engine) as session, session.begin():
            return await add_challenge(session, [(p.user_id, joined) for p in people])

    async def private_task(self, person: MuseUser) -> NovaTarefa:
        async with AsyncSession(self.engine) as session, session.begin():
            new = NovaTarefa(texto=MARKER, origem=Origem.TEXTO, peso=3, quando=TASK_TIME)
            await RepositorioTarefasSQL(session).criar(person.user_id, [new], NOW)
        return new

    async def marks(self, user_id: UsuarioId) -> list[tuple[ChallengeId, str]]:
        async with AsyncSession(self.engine) as session:
            rows = await session.execute(
                text("SELECT desafio_id, dia FROM marcacoes WHERE usuario_id = :u ORDER BY dia"),
                {"u": user_id},
            )
            return [(ChallengeId(row.desafio_id), row.dia.isoformat()) for row in rows]

    async def event_count(self, user_id: UsuarioId) -> int:
        async with AsyncSession(self.engine) as session:
            count = await session.scalar(
                text(
                    "SELECT count(*) FROM eventos "
                    "WHERE usuario_id = :u AND tipo = 'desafio.marcado'"
                ),
                {"u": user_id},
            )
            return int(count or 0)


@pytest.fixture
async def world() -> AsyncIterator[World]:
    async with open_engine() as engine:
        try:
            yield World(engine, FakeRelogio(NOW))
        finally:
            async with engine.begin() as connection:
                owners = "SELECT id FROM usuarios WHERE canal = 'teste_sql_desafio'"
                for table in ("tarefas", "eventos", "apelidos"):
                    await connection.execute(
                        text(f"DELETE FROM {table} WHERE usuario_id IN ({owners})")  # noqa: S608
                    )


def _dump(output: ChallengesOutput | MarkChallengeOutput) -> str:
    return json.dumps(output.model_dump(mode="json"), ensure_ascii=False)


async def test_marks_today_once_and_yesterday(world: World) -> None:
    ana = await world.person("Ana")
    challenge = await world.challenge(ana, joined=NOW - timedelta(days=1))
    tomorrow = NOW + timedelta(days=1)
    world.clock = FakeRelogio(tomorrow)

    first = await world.tools.mark_challenge(ana, None, "hoje")
    again = await world.tools.mark_challenge(ana, None, "hoje")
    yesterday = await world.tools.mark_challenge(ana, challenge, "ontem")

    assert first.status is MarkChallengeStatus.MARKED
    assert first.title == "Leitura · Ana · 7 dias"
    assert again.status is MarkChallengeStatus.ALREADY_MARKED
    assert yesterday.status is MarkChallengeStatus.MARKED
    assert await world.marks(ana.user_id) == [
        (challenge, TODAY.isoformat()),
        (challenge, (TODAY + timedelta(days=1)).isoformat()),
    ]
    assert await world.event_count(ana.user_id) == 2


async def test_day_follows_the_person_timezone(world: World) -> None:
    ana = await world.person("Ana")
    await world.challenge(ana)
    # 02h UTC do dia seguinte ainda é o mesmo dia em São Paulo.
    world.clock = FakeRelogio(NOW.replace(hour=2) + timedelta(days=1))

    await world.tools.mark_challenge(ana, None, "hoje")

    assert [day for _, day in await world.marks(ana.user_id)] == [TODAY.isoformat()]


async def test_more_than_one_challenge_returns_options(world: World) -> None:
    ana = await world.person("Ana")
    first = await world.challenge(ana)
    second = await world.challenge(ana)

    asked = await world.tools.mark_challenge(ana, None, "hoje")
    assert asked.status is MarkChallengeStatus.CHOOSE
    assert {option.challenge_id for option in asked.options} == {first, second}
    assert await world.marks(ana.user_id) == []

    await world.tools.mark_challenge(ana, first, "hoje")
    repeated = await world.tools.mark_challenge(ana, None, "hoje")
    assert repeated.status is MarkChallengeStatus.CHOOSE
    assert [o.already_marked for o in repeated.options if o.challenge_id == first] == [True]
    assert await world.marks(ana.user_id) == [(first, TODAY.isoformat())]


async def test_stranger_unknown_and_impossible_day_do_not_mark(world: World) -> None:
    ana = await world.person("Ana")
    eva = await world.person("Eva")
    challenge = await world.challenge(ana)

    for wanted in (challenge, ChallengeId(uuid4())):
        refused = await world.tools.mark_challenge(eva, wanted, "hoje")
        assert refused.status is MarkChallengeStatus.NOT_FOUND
        assert refused.title is None
    before_start = await world.tools.mark_challenge(ana, challenge, "ontem")
    assert before_start.status is MarkChallengeStatus.DAY_NOT_ALLOWED
    none = await world.tools.mark_challenge(eva, None, "hoje")
    assert none.status is MarkChallengeStatus.NO_CHALLENGE
    assert await world.marks(ana.user_id) == []
    assert await world.marks(eva.user_id) == []


@pytest.mark.parametrize("rooms", [True, False])
async def test_session_url_only_with_rooms_and_running_challenge(world: World, rooms: bool) -> None:
    ana = await world.person("Ana")
    running = await world.challenge(ana)
    upcoming = await world.challenge(ana)
    finished = await world.challenge(ana)
    waiting = await world.challenge(ana)
    async with world.engine.begin() as connection:
        for challenge, change in (
            (upcoming, "inicio = inicio + 1"),
            (finished, "inicio = inicio - 7"),
            (waiting, "liberado_em = NULL"),
        ):
            await connection.execute(
                text(f"UPDATE desafios SET {change} WHERE id = :id"),  # noqa: S608
                {"id": challenge},
            )
    base = "https://tehia.example" if rooms else None
    tools = SqlMuseChallenges(
        world.engine, world.clock, Textos.carregar(), "s" * 32, session_base=base
    )

    shown = (await tools.show_challenges(ana)).challenges

    urls = {item.challenge_id: item.session_url for item in shown}
    assert set(urls) == {running, upcoming, finished, waiting}
    expected = f"{base}/desafios/{running}/sala" if rooms else None
    assert urls == {running: expected, upcoming: None, finished: None, waiting: None}


async def test_small_group_hides_total_and_goal(world: World) -> None:
    people = [await world.person(name) for name in ("Ana", "Leo", "Rui")]
    await world.challenge(*people)

    (small,) = (await world.tools.show_challenges(people[0])).challenges
    assert (small.group_total, small.group_goal) == (None, None)


async def test_shows_board_total_goal_and_ready_phrases_without_private_data(
    world: World,
) -> None:
    ana, leo, rui, bia = [await world.person(n) for n in ("Ana", "Leo", "Rui", "Bia")]
    challenge = await world.challenge(ana, leo, rui, bia)
    await world.private_task(ana)
    await world.private_task(leo)
    marked = await world.tools.mark_challenge(leo, challenge, "hoje")

    shown = await world.tools.show_challenges(ana)

    (item,) = shown.challenges
    assert item.challenge_id == challenge
    assert (item.group_total, item.group_goal) == (1, 17)
    assert item.feed == ("Leo leu hoje",)
    # Quem está com 0 ponto só aparece para si.
    assert [(row.nickname, row.points) for row in item.board] == [("Leo", 1), ("Ana", 0)]
    assert "Rui" not in _dump(shown)
    assert "Bia" not in _dump(shown)
    assert "Leo" not in shown.message
    assert "Leo" not in marked.message
    hidden = [MARKER, "13:47", "10:47", *(str(p.user_id) for p in (ana, leo, rui, bia))]
    again = await world.tools.mark_challenge(leo, None, "hoje")
    for output in (shown, marked, again):
        for secret in hidden:
            assert secret not in _dump(output)


async def test_completing_a_task_by_muse_never_marks_a_challenge(world: World) -> None:
    ana = await world.person("Ana")
    await world.challenge(ana)
    await world.private_task(ana)
    gamification = SqlGamification(world.engine, world.clock, FakeConfiguracao(), Textos.carregar())
    action = await gamification.next_action(ana)
    assert action.task is not None

    done = await gamification.record_completion(ana, action.task.task_id)

    assert done.completed
    assert await world.marks(ana.user_id) == []
    async with world.engine.begin() as connection:
        for table in ("pontos_eventos", "sequencias", "dias", "perguntas"):
            await connection.execute(
                text(f"DELETE FROM {table} WHERE usuario_id = :u"),  # noqa: S608
                {"u": ana.user_id},
            )


def _settings(*, challenges: bool) -> Settings:
    return Settings(
        DATABASE_URL=URL,
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        ADMIN_API_TOKEN=None,
        MUSE_ATIVO=True,
        MUSE_URL_BASE=BASE,
        MUSE_SEGREDO=SECRET,
        MUSE_OAUTH_REDIRECT_URIS=REDIRECT_URI,
        WEB_ATIVA=challenges,
        DESAFIOS_ATIVOS=challenges,
        WEB_URL_BASE=BASE,
        WEB_SEGREDO="w" * 40,
        SMTP_HOST="smtp.invalid",
        EMAIL_REMETENTE="oi@t.example",
    )


@asynccontextmanager
async def serving(*, challenges: bool) -> AsyncIterator[httpx.AsyncClient]:
    app = criar_app(_settings(challenges=challenges), fila=FakeFila())
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=BASE) as client,
    ):
        yield client


async def rpc(
    client: httpx.AsyncClient, tokens: Tokens, method: str, params: dict[str, object]
) -> httpx.Response:
    return await client.post(
        "/muse/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        headers={
            "authorization": f"Bearer {tokens.access}",
            "accept": "application/json, text/event-stream",
        },
    )


async def tool_names(client: httpx.AsyncClient, tokens: Tokens) -> list[str]:
    response = await rpc(client, tokens, "tools/list", {})
    return [tool["name"] for tool in response.json()["result"]["tools"]]


async def call(client: httpx.AsyncClient, tokens: Tokens, name: str) -> str:
    """A resposta inteira da ferramenta, em texto."""
    response = await rpc(client, tokens, "tools/call", {"name": name, "arguments": {}})
    assert response.status_code == 200, response.text
    return json.dumps(response.json()["result"], ensure_ascii=False)


async def link(world: World, client: httpx.AsyncClient, person: MuseUser) -> Tokens:
    code = await issue_link_code(world.engine, SECRET, person.user_id)
    return await connect(client, BASE, REDIRECT_URI, code)


async def forget_connector(world: World, person: MuseUser, *tokens: Tokens) -> None:
    """A pessoa em si é apagada pela fixture; aqui só o que o conector criou."""
    async with sql_repository_scope(world.engine)() as repository:
        await repository.unlink(person.user_id)
    async with world.engine.begin() as connection:
        for item in tokens:
            for table in ("muse_authorization_requests", "muse_clients"):
                await connection.execute(
                    text(f"DELETE FROM {table} WHERE client_id = :c"),  # noqa: S608
                    {"c": item.client_id},
                )


async def test_flag_off_changes_nothing(world: World) -> None:
    ana = await world.person("Ana")
    await world.challenge(ana)
    async with serving(challenges=False) as client:
        tokens = await link(world, client, ana)

        assert len(await tool_names(client, tokens)) == 9
        assert "Essa ferramenta não existe." in await call(client, tokens, "ver_desafios")
    await forget_connector(world, ana, tokens)


async def test_old_consent_is_kept_but_reconnecting_unlocks_the_challenges(world: World) -> None:
    ana = await world.person("Ana")
    challenge = await world.challenge(ana)
    async with serving(challenges=False) as client:
        old = await link(world, client, ana)
    async with serving(challenges=True) as client:
        assert len(await tool_names(client, old)) == 9
        for name in ("ver_desafios", "marcar_desafio"):
            refused = await call(client, old, name)
            assert "conecte a Tehia de novo" in refused
            assert "Ana" not in refused
            assert str(challenge) not in refused
        assert await world.marks(ana.user_id) == []
        assert '"isError": false' in await call(client, old, "ver_progresso")

        new = await link(world, client, ana)

        assert len(await tool_names(client, new)) == 11
        assert "Leitura · Ana · 7 dias" in await call(client, new, "ver_desafios")
    await forget_connector(world, ana, old, new)


async def test_consent_is_checked_on_every_call(world: World) -> None:
    ana = await world.person("Ana")
    await world.challenge(ana)
    async with serving(challenges=True) as client:
        tokens = await link(world, client, ana)
        assert len(await tool_names(client, tokens)) == 11
        async with world.engine.begin() as connection:
            await connection.execute(
                text("UPDATE muse_links SET consent_version = :v WHERE user_id = :u"),
                {"v": CONSENT_VERSION, "u": ana.user_id},
            )

        assert "conecte a Tehia de novo" in await call(client, tokens, "marcar_desafio")
        assert await world.marks(ana.user_id) == []
    await forget_connector(world, ana, tokens)


async def test_feed_keeps_two_days_and_old_results_leave_the_list(world: World) -> None:
    ana = await world.person("Ana")
    await world.challenge(ana)
    await world.tools.mark_challenge(ana, None, "hoje")

    async def shown_after(days: int) -> ChallengesOutput:
        world.clock = FakeRelogio(NOW + timedelta(days=days))
        return await world.tools.show_challenges(ana)

    assert (await shown_after(1)).challenges[0].feed == ("Ana leu ontem",)
    assert (await shown_after(2)).challenges[0].feed == ()
    # 7 dias de desafio: o resultado fica mais 7 dias e depois sai.
    assert (await shown_after(13)).challenges[0].situation == "finished"
    assert (await shown_after(14)).challenges == ()
