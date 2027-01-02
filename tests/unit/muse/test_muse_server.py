import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, time
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI
from mcp.server.auth.provider import AccessToken
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.muse import FakeMuseRepository, fake_repository_scope

from tehia.adaptadores.configuracao.muse import MuseConfig
from tehia.apps.api.composicao import MuseDependencies, criar_app
from tehia.apps.api.muse.contracts import (
    ChallengePort,
    ChallengesOutput,
    CompletionOutput,
    CreateTaskOutput,
    CreateTaskStatus,
    DailySummaryOutput,
    DayChoice,
    GamificationPort,
    GuildsOutput,
    GuildsStatus,
    ListTasksOutput,
    MarkChallengeOutput,
    MarkChallengeStatus,
    MuseUser,
    NextActionOutput,
    ProgressOutput,
    RemoveTaskOutput,
    RemoveTaskStatus,
    RescheduleTaskOutput,
    RescheduleTaskStatus,
    SummaryPort,
    TaskPort,
    UndoOutput,
    UndoStatus,
    WeightName,
)
from tehia.apps.api.muse.guard import RateLimiter
from tehia.apps.api.muse.server import (
    FAILURE_MESSAGE,
    FORBIDDEN_MESSAGE,
    INVALID_ARGUMENTS_MESSAGE,
    OLD_CHANGE_CONSENT_MESSAGE,
    OLD_CONSENT_MESSAGE,
    OLD_TASK_CONSENT_MESSAGE,
    RATE_LIMITED_MESSAGE,
    UNKNOWN_TOOL_MESSAGE,
    MuseTools,
    build_mcp_app,
)
from tehia.modulos.muse.dominio.credentials import SCOPE_READ, SCOPE_WRITE
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
BASE = "https://t.example"
CONFIG = MuseConfig(base_url=BASE, secret="x" * 32)
FULL_ACCESS = "full-token"
READ_ACCESS = "read-token"
OLD_CONSENT_ACCESS = "old-consent-token"
UNKNOWN_ACCESS = "nope"
USER = MuseUser(
    user_id=UsuarioId(uuid4()),
    timezone="America/Sao_Paulo",
    challenges_consented=True,
    tasks_consented=True,
    task_changes_consented=True,
)
CREATE_ONLY_ACCESS = "create-only-token"
CREATE_ONLY_USER = MuseUser(
    user_id=UsuarioId(uuid4()), timezone="America/Sao_Paulo", tasks_consented=True
)
OLD_USER = MuseUser(user_id=UsuarioId(uuid4()), timezone="America/Sao_Paulo")


@dataclass
class FakeGamification(GamificationPort):
    completed: list[tuple[UsuarioId, UUID]] = field(default_factory=list)
    calls: int = 0
    failure: Exception | None = None

    def _hit(self) -> None:
        self.calls += 1
        if self.failure is not None:
            raise self.failure

    async def show_progress(self, user: MuseUser) -> ProgressOutput:
        self._hit()
        return ProgressOutput(
            message="Seu dia.",
            points_today=2,
            daily_goal=3,
            completed_today=1,
            current_streak=1,
            longest_streak=4,
        )

    async def next_action(self, user: MuseUser) -> NextActionOutput:
        self._hit()
        return NextActionOutput(message="Nada pendente.", task=None)

    async def record_completion(self, user: MuseUser, task_id: UUID) -> CompletionOutput:
        self._hit()
        self.completed.append((user.user_id, task_id))
        return CompletionOutput(message="Feito.", completed=True, points_today=3, daily_goal=3)

    async def show_guilds(self, user: MuseUser) -> GuildsOutput:
        self._hit()
        return GuildsOutput(message="Sem guilda.", status=GuildsStatus.NO_GUILD)


class FakeAuthority:
    async def load_access_token(self, token: str) -> AccessToken | None:
        both = [SCOPE_READ, SCOPE_WRITE]
        scopes = {
            FULL_ACCESS: both,
            OLD_CONSENT_ACCESS: both,
            CREATE_ONLY_ACCESS: both,
            READ_ACCESS: [SCOPE_READ],
        }.get(token)
        if scopes is None:
            return None
        return AccessToken(token=token, client_id="c", scopes=scopes, resource=CONFIG.mcp_url)

    async def user_for_token(self, token: str) -> MuseUser | None:
        if token == OLD_CONSENT_ACCESS:
            return OLD_USER
        if token == CREATE_ONLY_ACCESS:
            return CREATE_ONLY_USER
        return USER if token in (FULL_ACCESS, READ_ACCESS) else None


@dataclass
class Harness:
    client: httpx.AsyncClient
    gamification: FakeGamification
    events: FakeEventos

    async def rpc(
        self,
        method: str,
        params: dict[str, object] | None = None,
        token: str | None = FULL_ACCESS,
        **headers: str,
    ) -> httpx.Response:
        sent = {"accept": "application/json, text/event-stream", **headers}
        if token is not None:
            sent["authorization"] = f"Bearer {token}"
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
        return await self.client.post("/muse/mcp", json=body, headers=sent)

    async def call(
        self, name: str, arguments: dict[str, object] | None = None, token: str = FULL_ACCESS
    ) -> dict[str, object]:
        response = await self.rpc(
            "tools/call", {"name": name, "arguments": arguments or {}}, token=token
        )
        assert response.status_code == 200, response.text
        result: dict[str, object] = response.json()["result"]
        return result


@dataclass
class FakeChallenges(ChallengePort):
    marked: list[tuple[UsuarioId, UUID | None, DayChoice]] = field(default_factory=list)

    async def show_challenges(self, user: MuseUser) -> ChallengesOutput:
        return ChallengesOutput(message="Desafios.")

    async def mark_challenge(
        self, user: MuseUser, challenge_id: UUID | None, day: DayChoice
    ) -> MarkChallengeOutput:
        self.marked.append((user.user_id, challenge_id, day))
        return MarkChallengeOutput(message="Marcado.", status=MarkChallengeStatus.MARKED)


@dataclass
class FakeTasks(TaskPort):
    created: list[tuple[UsuarioId, str, WeightName, datetime | None]] = field(default_factory=list)
    changes: list[tuple[UsuarioId, str, UUID | None, datetime | None]] = field(default_factory=list)

    async def list_tasks(self, user: MuseUser) -> ListTasksOutput:
        return ListTasksOutput(message="Tarefas.")

    async def create_task(
        self, user: MuseUser, text: str, weight: WeightName, due: datetime | None
    ) -> CreateTaskOutput:
        self.created.append((user.user_id, text, weight, due))
        return CreateTaskOutput(message="Anotei.", status=CreateTaskStatus.CREATED)

    async def remove_task(self, user: MuseUser, task_id: UUID) -> RemoveTaskOutput:
        self.changes.append((user.user_id, "remover", task_id, None))
        return RemoveTaskOutput(message="Tirei.", status=RemoveTaskStatus.REMOVED)

    async def reschedule_task(
        self, user: MuseUser, task_id: UUID, due: datetime
    ) -> RescheduleTaskOutput:
        self.changes.append((user.user_id, "remarcar", task_id, due))
        return RescheduleTaskOutput(message="Ok.", status=RescheduleTaskStatus.RESCHEDULED)

    async def undo_last_change(self, user: MuseUser) -> UndoOutput:
        self.changes.append((user.user_id, "desfazer", None, None))
        return UndoOutput(message="Desfiz.", status=UndoStatus.UNDONE)


@dataclass
class FakeSummary(SummaryPort):
    pending: str | None = "Quer um resumo?"
    chosen: list[tuple[UsuarioId, bool, time | None]] = field(default_factory=list)

    async def question(self, user: MuseUser) -> str | None:
        question, self.pending = self.pending, None
        return question

    async def set_daily_summary(
        self, user: MuseUser, on: bool, at: time | None
    ) -> DailySummaryOutput:
        self.chosen.append((user.user_id, on, at))
        return DailySummaryOutput(message="Feito.", on=on, time="20:00")


@asynccontextmanager
async def running(
    challenges: ChallengePort | None = None,
    tasks: TaskPort | None = None,
    summary: SummaryPort | None = None,
) -> AsyncIterator[Harness]:
    gamification = FakeGamification()
    events = FakeEventos()
    authority = FakeAuthority()
    tools = MuseTools(
        gamification,
        authority,
        events,
        FakeRelogio(NOW),
        RateLimiter(),
        challenges,
        tasks=tasks,
        summary=summary,
    )
    server, app = build_mcp_app(CONFIG, tools, authority)
    async with (
        server.session_manager.run(),
        httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=BASE) as client,
    ):
        yield Harness(client, gamification, events)


def _texts(result: dict[str, object]) -> list[str]:
    content = result["content"]
    assert isinstance(content, list)
    return [item["text"] for item in content]


async def test_without_token_is_401_pointing_to_the_metadata() -> None:
    async with running() as harness:
        response = await harness.rpc("tools/list", token=None)
        assert response.status_code == 401
        assert (
            f'resource_metadata="{BASE}/.well-known/oauth-protected-resource/muse/mcp"'
            in response.headers["www-authenticate"]
        )
        assert (await harness.rpc("tools/list", token=UNKNOWN_ACCESS)).status_code == 401
        metadata = await harness.client.get("/.well-known/oauth-protected-resource/muse/mcp")
        assert metadata.json()["authorization_servers"] == [f"{BASE}/muse"]


async def test_unknown_host_and_origin_are_refused() -> None:
    async with running() as harness:
        assert (await harness.rpc("tools/list", host="evil.example")).status_code == 421
        assert (await harness.rpc("tools/list", origin="https://evil.example")).status_code == 403
        assert (await harness.rpc("tools/list", origin=BASE)).status_code == 200


async def test_lists_the_four_tools_with_annotations_and_closed_schemas() -> None:
    async with running() as harness:
        tools = (await harness.rpc("tools/list")).json()["result"]["tools"]

    assert [tool["name"] for tool in tools] == [
        "ver_progresso",
        "proxima_acao",
        "registrar_conclusao",
        "ver_guilda",
    ]
    for tool in tools:
        assert all(tool[key] for key in ("title", "description", "outputSchema"))
        assert tool["inputSchema"]["additionalProperties"] is False
        writes = tool["name"] == "registrar_conclusao"
        assert tool["annotations"]["readOnlyHint"] is not writes
        assert tool["annotations"]["destructiveHint"] is False
        assert tool["annotations"]["idempotentHint"] is True
        assert list(tool["inputSchema"].get("properties", {})) == (["task_id"] if writes else [])


async def test_task_tools_take_only_structured_fields() -> None:
    tasks = FakeTasks()
    async with running(tasks=tasks) as harness:
        tools = {
            tool["name"]: tool
            for tool in (await harness.rpc("tools/list")).json()["result"]["tools"]
        }
        await harness.call("criar_tarefa", {"text": "regar"})
        await harness.call(
            "criar_tarefa",
            {"text": "ler", "weight": "leve", "due": "2026-12-27T18:00:00-03:00"},
        )
        bad: tuple[dict[str, object], ...] = (
            {},
            {"text": "x", "weight": 3},
            {"text": "x", "due": "2026-12-27T18:00:00"},
            {"text": "x", "usuario_id": str(uuid4())},
        )
        refused = [await harness.call("criar_tarefa", arguments) for arguments in bad]
        read_only = await harness.call("criar_tarefa", {"text": "x"}, token=READ_ACCESS)
        listed = await harness.call("listar_tarefas", token=READ_ACCESS)

    assert set(tools["criar_tarefa"]["inputSchema"]["properties"]) == {"text", "weight", "due"}
    assert tools["criar_tarefa"]["annotations"]["readOnlyHint"] is False
    assert tools["criar_tarefa"]["annotations"]["idempotentHint"] is False
    assert tools["listar_tarefas"]["annotations"]["readOnlyHint"] is True
    assert [(user, text, weight) for user, text, weight, _ in tasks.created] == [
        (USER.user_id, "regar", "media"),
        (USER.user_id, "ler", "leve"),
    ]
    assert tasks.created[1][3] == datetime(2026, 12, 27, 21, tzinfo=UTC)
    assert all(_texts(result) == [INVALID_ARGUMENTS_MESSAGE] for result in refused)
    assert _texts(read_only) == [FORBIDDEN_MESSAGE]
    assert "isError" not in listed or listed["isError"] is False


async def test_old_consent_lists_but_does_not_create_tasks() -> None:
    tasks = FakeTasks()
    async with running(tasks=tasks) as harness:
        listed = await harness.rpc("tools/list", token=OLD_CONSENT_ACCESS)
        refused = await harness.call("criar_tarefa", {"text": "x"}, token=OLD_CONSENT_ACCESS)

    names = [tool["name"] for tool in listed.json()["result"]["tools"]]
    assert "listar_tarefas" in names
    assert "criar_tarefa" not in names
    assert _texts(refused) == [OLD_TASK_CONSENT_MESSAGE]
    assert tasks.created == []


_CHANGE_TOOLS = ("remover_tarefa", "remarcar_tarefa", "desfazer_alteracao")


def _change_arguments(name: str) -> dict[str, object]:
    if name == "desfazer_alteracao":
        return {}
    due = {"due": "2026-12-28T09:00:00-03:00"} if name == "remarcar_tarefa" else {}
    return {"task_id": str(uuid4()), **due}


async def test_change_tools_are_structured_writes() -> None:
    tasks = FakeTasks()
    async with running(tasks=tasks) as harness:
        tools = {
            tool["name"]: tool
            for tool in (await harness.rpc("tools/list")).json()["result"]["tools"]
        }
        for name in _CHANGE_TOOLS:
            await harness.call(name, _change_arguments(name))
        read_only = [
            await harness.call(name, _change_arguments(name), token=READ_ACCESS)
            for name in _CHANGE_TOOLS
        ]
        refused = [
            await harness.call("remover_tarefa", {"task_id": str(uuid4()), "user_id": "x"}),
            await harness.call("remarcar_tarefa", {"task_id": str(uuid4())}),
            await harness.call(
                "remarcar_tarefa", {"task_id": str(uuid4()), "due": "2026-12-28T09:00:00"}
            ),
            await harness.call("desfazer_alteracao", {"task_id": str(uuid4())}),
        ]

    fields = [set(tools[name]["inputSchema"].get("properties", {})) for name in _CHANGE_TOOLS]
    assert fields == [{"task_id"}, {"task_id", "due"}, set()]
    for name in _CHANGE_TOOLS:
        assert tools[name]["annotations"]["readOnlyHint"] is False
        assert tools[name]["annotations"]["idempotentHint"] is True
    assert [tools[name]["annotations"]["destructiveHint"] for name in _CHANGE_TOOLS] == [
        True,
        False,
        True,
    ]
    assert [(user, kind) for user, kind, _, _ in tasks.changes] == [
        (USER.user_id, "remover"),
        (USER.user_id, "remarcar"),
        (USER.user_id, "desfazer"),
    ]
    assert all(_texts(result) == [FORBIDDEN_MESSAGE] for result in read_only)
    assert all(_texts(result) == [INVALID_ARGUMENTS_MESSAGE] for result in refused)


@pytest.mark.parametrize("token", [OLD_CONSENT_ACCESS, CREATE_ONLY_ACCESS])
async def test_change_tools_need_a_consent_that_cites_them(token: str) -> None:
    tasks = FakeTasks()
    async with running(tasks=tasks) as harness:
        listed = await harness.rpc("tools/list", token=token)
        refused = [
            await harness.call(name, _change_arguments(name), token=token) for name in _CHANGE_TOOLS
        ]

    names = {tool["name"] for tool in listed.json()["result"]["tools"]}
    assert names.isdisjoint(_CHANGE_TOOLS)
    assert all(_texts(result) == [OLD_CHANGE_CONSENT_MESSAGE] for result in refused)
    assert tasks.changes == []


async def test_without_the_challenge_port_the_tools_do_not_exist() -> None:
    async with running() as harness:
        result = await harness.call("marcar_desafio")

        assert _texts(result) == [UNKNOWN_TOOL_MESSAGE]


async def test_old_consent_neither_lists_nor_runs_the_challenge_tools() -> None:
    challenges = FakeChallenges()
    attempts: tuple[tuple[str, dict[str, object]], ...] = (
        ("ver_desafios", {}),
        ("marcar_desafio", {"challenge_id": str(uuid4())}),
        ("marcar_desafio", {"day": "nunca"}),
    )
    async with running(challenges) as harness:
        listed = await harness.rpc("tools/list", token=OLD_CONSENT_ACCESS)
        refused = [
            await harness.call(name, arguments, token=OLD_CONSENT_ACCESS)
            for name, arguments in attempts
        ]
        kept = await harness.call("ver_progresso", token=OLD_CONSENT_ACCESS)

    assert [tool["name"] for tool in listed.json()["result"]["tools"]] == [
        "ver_progresso",
        "proxima_acao",
        "registrar_conclusao",
        "ver_guilda",
    ]
    assert [_texts(result) for result in refused] == [[OLD_CONSENT_MESSAGE]] * 3
    assert challenges.marked == []
    assert _texts(kept)[0] == "Seu dia."


async def test_challenge_tools_take_only_day_and_challenge() -> None:
    challenges = FakeChallenges()
    challenge_id = uuid4()
    async with running(challenges) as harness:
        tools = (await harness.rpc("tools/list")).json()["result"]["tools"]
        await harness.call("ver_desafios")
        await harness.call("marcar_desafio")
        await harness.call("marcar_desafio", {"challenge_id": str(challenge_id), "day": "ontem"})
        bad = [
            await harness.call("marcar_desafio", {"day": "2026-12-20"}),
            await harness.call("marcar_desafio", {"text": "x"}),
            await harness.call("ver_desafios", {"user_id": str(uuid4())}),
        ]
        refused = await harness.call("marcar_desafio", token=READ_ACCESS)
        events = harness.events.registrados

    assert [tool["name"] for tool in tools][4:] == ["ver_desafios", "marcar_desafio"]
    assert all(tool["inputSchema"]["additionalProperties"] is False for tool in tools)
    assert list(tools[5]["inputSchema"]["properties"]) == ["challenge_id", "day"]
    assert challenges.marked == [
        (USER.user_id, None, "hoje"),
        (USER.user_id, challenge_id, "ontem"),
    ]
    assert [_texts(result) for result in bad] == [[INVALID_ARGUMENTS_MESSAGE]] * 3
    assert _texts(refused) == [FORBIDDEN_MESSAGE]
    assert str(challenge_id) not in repr(events)


async def test_each_tool_returns_structured_output_and_message() -> None:
    task_id = uuid4()
    async with running() as harness:
        progress = await harness.call("ver_progresso")
        action = await harness.call("proxima_acao")
        done = await harness.call("registrar_conclusao", {"task_id": str(task_id)})
        guilds = await harness.call("ver_guilda")
        completed = harness.gamification.completed
        events = harness.events.registrados

    assert _texts(progress)[0] == "Seu dia."
    assert json.loads(_texts(progress)[1])["points_today"] == 2
    assert progress["structuredContent"] == {
        "message": "Seu dia.",
        "points_today": 2,
        "daily_goal": 3,
        "completed_today": 1,
        "current_streak": 1,
        "longest_streak": 4,
    }
    assert _texts(action)[0] == "Nada pendente."
    assert _texts(done)[0] == "Feito."
    assert _texts(guilds)[0] == "Sem guilda."
    assert completed == [(USER.user_id, task_id)]
    assert [event.dados["ferramenta"] for event in events] == [
        "ver_progresso",
        "proxima_acao",
        "registrar_conclusao",
        "ver_guilda",
    ]
    assert str(task_id) not in repr(events)


async def test_read_only_token_cannot_write() -> None:
    async with running() as harness:
        result = await harness.call(
            "registrar_conclusao", {"task_id": str(uuid4())}, token=READ_ACCESS
        )
        await harness.call("ver_progresso", token=READ_ACCESS)

        assert result["isError"] is True
        assert _texts(result) == [FORBIDDEN_MESSAGE]
        assert harness.gamification.completed == []
        assert harness.events.registrados[0].dados["resultado"] == "sem_permissao"


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("ver_progresso", {"user_id": str(uuid4())}),
        ("proxima_acao", {"text": "x"}),
        ("ver_guilda", {"a": 1}),
        ("registrar_conclusao", {"task_id": str(uuid4()), "phone": "1"}),
        ("registrar_conclusao", {"task_id": "nao-e-uuid"}),
        ("registrar_conclusao", {}),
    ],
)
async def test_extra_or_bad_arguments_are_refused(name: str, arguments: dict[str, object]) -> None:
    async with running() as harness:
        result = await harness.call(name, arguments)

        assert result["isError"] is True
        assert _texts(result) == [INVALID_ARGUMENTS_MESSAGE]
        assert harness.gamification.calls == 0


async def test_internal_error_is_neutral() -> None:
    async with running() as harness:
        harness.gamification.failure = RuntimeError("SELECT segredo FROM tarefas")
        response = await harness.rpc("tools/call", {"name": "ver_progresso", "arguments": {}})

        assert "segredo" not in response.text
        assert _texts(response.json()["result"]) == [FAILURE_MESSAGE]
        assert harness.events.registrados[0].dados["resultado"] == "erro"


async def test_thirty_first_call_has_no_effect() -> None:
    async with running() as harness:
        for _ in range(30):
            await harness.call("ver_progresso")
        result = await harness.call("registrar_conclusao", {"task_id": str(uuid4())})

        assert _texts(result) == [RATE_LIMITED_MESSAGE]
        assert harness.gamification.completed == []
        assert len(harness.events.registrados) == 30


def _app(**variables: object) -> FastAPI:
    settings = Settings.model_validate(variables)
    muse = MuseDependencies(
        repository=fake_repository_scope(FakeMuseRepository()),
        gamification=FakeGamification(),
        events=FakeEventos(),
        clock=FakeRelogio(NOW),
    )
    return criar_app(settings, fila=FakeFila(), mensagens=FakeMensagensRecebidas(), muse=muse)


_CONNECTOR_PATHS = (
    "/muse/mcp",
    "/muse/authorize",
    "/muse/autorizar",
    "/muse/token",
    "/muse/register",
    "/muse/revoke",
    "/.well-known/oauth-authorization-server/muse",
    "/.well-known/oauth-protected-resource/muse/mcp",
)


async def test_flag_off_leaves_connector_routes_as_404() -> None:
    app = _app(MUSE_ATIVO=False)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=BASE) as client:
        for path in _CONNECTOR_PATHS:
            for method in ("GET", "POST"):
                response = await client.request(method, path)
                assert response.status_code == 404, f"{method} {path}"
        assert (await client.get("/health")).status_code == 200


async def test_flag_on_mounts_the_connector_without_touching_other_routes() -> None:
    app = _app(MUSE_ATIVO=True, MUSE_URL_BASE=BASE, MUSE_SEGREDO="s" * 40)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=BASE) as client,
    ):
        unauthorized = await client.post("/muse/mcp", json={})
        assert unauthorized.status_code == 401
        assert "resource_metadata" in unauthorized.headers["www-authenticate"]
        for path in _CONNECTOR_PATHS[-2:]:
            assert (await client.get(path)).status_code == 200, path
            foreign = await client.get(path, headers={"host": "evil.example"})
            assert foreign.status_code == (421 if "authorization-server" in path else 200)
        foreign = await client.post("/muse/token", headers={"host": "evil.example"})
        assert foreign.status_code == 421

        assert (await client.get("/health")).json() == {"status": "ok"}
        for path in ("/", "/nada", "/muse", "/muse/outra", "/.well-known/oauth-protected-resource"):
            missing = await client.get(path)
            assert (missing.status_code, missing.json()) == (404, {"detail": "Not Found"}), path


async def test_single_game_descriptions_do_not_mention_the_goal() -> None:
    authority = FakeAuthority()
    tools = MuseTools(
        FakeGamification(),
        authority,
        FakeEventos(),
        FakeRelogio(NOW),
        RateLimiter(),
        single_game=True,
    )
    server, app = build_mcp_app(CONFIG, tools, authority)
    async with (
        server.session_manager.run(),
        httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=BASE) as client,
    ):
        response = await Harness(client, FakeGamification(), FakeEventos()).rpc("tools/list")

    described = {tool["name"]: tool["description"] for tool in response.json()["result"]["tools"]}
    assert "pontos de hoje" in described["ver_progresso"]
    assert "ponto" not in described["registrar_conclusao"].lower()
    for name in ("ver_progresso", "registrar_conclusao"):
        assert "meta" not in described[name].lower()


async def test_summary_question_goes_with_the_first_answer_only() -> None:
    async with running(summary=FakeSummary()) as harness:
        first = await harness.call("ver_progresso")
        second = await harness.call("ver_progresso")

    assert "Seu dia.\n\nQuer um resumo?" in _texts(first)[0]
    assert "Quer um resumo?" not in _texts(second)[0]


async def test_set_daily_summary_needs_write_access() -> None:
    summary = FakeSummary()
    async with running(summary=summary) as harness:
        tools = (await harness.rpc("tools/list")).json()["result"]["tools"]
        refused = await harness.call("set_daily_summary", {"on": True}, token=READ_ACCESS)
        await harness.call("set_daily_summary", {"on": True, "time": "20:00"})
        await harness.call("set_daily_summary", {"on": False})
        invalid = await harness.call("set_daily_summary", {"on": True, "time": "08:00"})

    assert "set_daily_summary" in [tool["name"] for tool in tools]
    assert _texts(refused) == [FORBIDDEN_MESSAGE]
    assert _texts(invalid) == [INVALID_ARGUMENTS_MESSAGE]
    assert summary.chosen == [(USER.user_id, True, time(20)), (USER.user_id, False, None)]
    # A própria ferramenta não carrega a pergunta junto.
    assert summary.pending == "Quer um resumo?"
