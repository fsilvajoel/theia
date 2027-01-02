"""Servidor MCP do conector do Muse: ferramentas sobre ``GamificationPort`` e ``ChallengePort``.

Usa o ``Server`` de baixo nível do SDK para que argumentos, erros e logs fiquem sob controle
do projeto. A pessoa vem só do token; nenhuma ferramenta
aceita identificação. Argumentos nunca vão ao log.
"""

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import datetime, time
from typing import Final, Protocol
from uuid import UUID

import structlog
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel.server import Server
from mcp.server.transport_security import TransportSecuritySettings
from mcp_types import (
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
    Tool,
    ToolAnnotations,
)
from pydantic import (
    AnyHttpUrl,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)
from starlette.applications import Starlette

from tehia.adaptadores.configuracao.muse import MuseConfig
from tehia.modulos.muse.dominio.credentials import ALL_SCOPES, SCOPE_READ
from tehia.shared.portas.eventos import EventosPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.resumo import valid_summary_time

from .contracts import (
    CREATE_TASK,
    LIST_TASKS,
    MARK_CHALLENGE,
    NEXT_ACTION,
    RECORD_COMPLETION,
    REMOVE_TASK,
    RESCHEDULE_TASK,
    SET_DAILY_SUMMARY,
    SHOW_CHALLENGES,
    SHOW_GUILD,
    SHOW_PROGRESS,
    UNDO_CHANGE,
    ChallengePort,
    ChallengesOutput,
    CompletionOutput,
    CreateTaskOutput,
    DailySummaryOutput,
    DayChoice,
    GamificationPort,
    GuildsOutput,
    ListTasksOutput,
    MarkChallengeOutput,
    MuseUser,
    NextActionOutput,
    ProgressOutput,
    RemoveTaskOutput,
    RescheduleTaskOutput,
    SummaryPort,
    TaskPort,
    ToolSpec,
    UndoOutput,
    WeightName,
    tool_description,
)
from .guard import HostPolicy, RateLimiter, ToolResult, record_usage

MCP_PATH: Final = "/muse/mcp"
_MAX_BODY_BYTES: Final = 64 * 1024

RATE_LIMITED_MESSAGE: Final = "Foram muitas chamadas em pouco tempo. Tente de novo em um minuto."
FORBIDDEN_MESSAGE: Final = (
    "Esta conexão é só de leitura. Para registrar, conecte a Tehia de novo autorizando a escrita."
)
INVALID_ARGUMENTS_MESSAGE: Final = "Não entendi o pedido. Confira os campos desta ferramenta."
OLD_CONSENT_MESSAGE: Final = (
    "Para usar os desafios, conecte a Tehia de novo e aceite o texto atualizado."
)
OLD_TASK_CONSENT_MESSAGE: Final = (
    "Para criar tarefas por aqui, conecte a Tehia de novo e aceite o texto atualizado."
)
OLD_CHANGE_CONSENT_MESSAGE: Final = (
    "Para remover, remarcar ou desfazer por aqui, conecte a Tehia de novo e aceite o texto "
    "atualizado."
)
UNKNOWN_TOOL_MESSAGE: Final = "Essa ferramenta não existe."
UNAUTHORIZED_MESSAGE: Final = "A conexão não vale mais. Conecte a Tehia de novo."
FAILURE_MESSAGE: Final = "Não consegui fazer isso agora. Tente de novo daqui a pouco."

_log = structlog.get_logger()


class TokenAuthority(Protocol):
    """O que o servidor precisa do provedor OAuth."""

    async def load_access_token(self, token: str) -> AccessToken | None: ...

    async def user_for_token(self, token: str) -> MuseUser | None: ...


class _NoArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class _CompletionArguments(_NoArguments):
    task_id: UUID


class _MarkArguments(_NoArguments):
    challenge_id: UUID | None = None
    day: DayChoice = "hoje"


class _TaskArguments(_NoArguments):
    task_id: UUID


class _RescheduleArguments(_TaskArguments):
    due: AwareDatetime


class _CreateTaskArguments(_NoArguments):
    text: str
    weight: WeightName = "media"
    due: AwareDatetime | None = None


class _DailySummaryArguments(_NoArguments):
    on: bool
    time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")

    @field_validator("time")
    @classmethod
    def _in_range(cls, value: str | None) -> str | None:
        # fromisoformat já recusa hora ou minuto impossível.
        if value is not None and not valid_summary_time(time.fromisoformat(value)):
            raise ValueError("horário fora do intervalo")
        return value


_Output = (
    ProgressOutput
    | NextActionOutput
    | CompletionOutput
    | GuildsOutput
    | ChallengesOutput
    | MarkChallengeOutput
    | ListTasksOutput
    | CreateTaskOutput
    | RemoveTaskOutput
    | RescheduleTaskOutput
    | UndoOutput
    | DailySummaryOutput
)


@dataclass(frozen=True, slots=True)
class _Binding:
    spec: ToolSpec
    arguments: type[_NoArguments]
    output: type[_Output]
    run: Callable[[GamificationPort, MuseUser, _NoArguments], Awaitable[_Output]]
    needs_challenge_consent: bool = False
    needs_task_consent: bool = False
    needs_change_consent: bool = False

    def allowed_for(self, user: MuseUser | None) -> bool:
        """O aceite gravado cobre a ferramenta?"""
        if self.needs_challenge_consent and not (user and user.challenges_consented):
            return False
        if self.needs_change_consent and not (user and user.task_changes_consented):
            return False
        return not self.needs_task_consent or bool(user and user.tasks_consented)


async def _progress(port: GamificationPort, user: MuseUser, _: _NoArguments) -> _Output:
    return await port.show_progress(user)


async def _next_action(port: GamificationPort, user: MuseUser, _: _NoArguments) -> _Output:
    return await port.next_action(user)


async def _completion(port: GamificationPort, user: MuseUser, arguments: _NoArguments) -> _Output:
    if not isinstance(arguments, _CompletionArguments):
        raise TypeError("argumentos de outra ferramenta")
    return await port.record_completion(user, arguments.task_id)


async def _guilds(port: GamificationPort, user: MuseUser, _: _NoArguments) -> _Output:
    return await port.show_guilds(user)


def _challenge_bindings(challenges: ChallengePort) -> tuple[_Binding, ...]:
    async def show(_: GamificationPort, user: MuseUser, __: _NoArguments) -> _Output:
        return await challenges.show_challenges(user)

    async def mark(_: GamificationPort, user: MuseUser, arguments: _NoArguments) -> _Output:
        if not isinstance(arguments, _MarkArguments):
            raise TypeError("argumentos de outra ferramenta")
        return await challenges.mark_challenge(user, arguments.challenge_id, arguments.day)

    return (
        _Binding(SHOW_CHALLENGES, _NoArguments, ChallengesOutput, show, True),
        _Binding(MARK_CHALLENGE, _MarkArguments, MarkChallengeOutput, mark, True),
    )


def _task_bindings(tasks: TaskPort) -> tuple[_Binding, ...]:
    async def show(_: GamificationPort, user: MuseUser, __: _NoArguments) -> _Output:
        return await tasks.list_tasks(user)

    async def create(_: GamificationPort, user: MuseUser, arguments: _NoArguments) -> _Output:
        if not isinstance(arguments, _CreateTaskArguments):
            raise TypeError("argumentos de outra ferramenta")
        due: datetime | None = arguments.due
        return await tasks.create_task(user, arguments.text, arguments.weight, due)

    async def remove(_: GamificationPort, user: MuseUser, arguments: _NoArguments) -> _Output:
        if not isinstance(arguments, _TaskArguments):
            raise TypeError("argumentos de outra ferramenta")
        return await tasks.remove_task(user, arguments.task_id)

    async def reschedule(_: GamificationPort, user: MuseUser, arguments: _NoArguments) -> _Output:
        if not isinstance(arguments, _RescheduleArguments):
            raise TypeError("argumentos de outra ferramenta")
        return await tasks.reschedule_task(user, arguments.task_id, arguments.due)

    async def undo(_: GamificationPort, user: MuseUser, __: _NoArguments) -> _Output:
        return await tasks.undo_last_change(user)

    changes = (
        _Binding(REMOVE_TASK, _TaskArguments, RemoveTaskOutput, remove),
        _Binding(RESCHEDULE_TASK, _RescheduleArguments, RescheduleTaskOutput, reschedule),
        _Binding(UNDO_CHANGE, _NoArguments, UndoOutput, undo),
    )
    return (
        _Binding(LIST_TASKS, _NoArguments, ListTasksOutput, show),
        _Binding(
            CREATE_TASK,
            _CreateTaskArguments,
            CreateTaskOutput,
            create,
            needs_task_consent=True,
        ),
        *(replace(binding, needs_change_consent=True) for binding in changes),
    )


def _summary_binding(summary: SummaryPort) -> _Binding:
    async def choose(_: GamificationPort, user: MuseUser, arguments: _NoArguments) -> _Output:
        if not isinstance(arguments, _DailySummaryArguments):
            raise TypeError("argumentos de outra ferramenta")
        at = None if arguments.time is None else time.fromisoformat(arguments.time)
        return await summary.set_daily_summary(user, arguments.on, at)

    return _Binding(SET_DAILY_SUMMARY, _DailySummaryArguments, DailySummaryOutput, choose)


_BINDINGS: Final = (
    _Binding(SHOW_PROGRESS, _NoArguments, ProgressOutput, _progress),
    _Binding(NEXT_ACTION, _NoArguments, NextActionOutput, _next_action),
    _Binding(RECORD_COMPLETION, _CompletionArguments, CompletionOutput, _completion),
    _Binding(SHOW_GUILD, _NoArguments, GuildsOutput, _guilds),
)


def _describe(binding: _Binding, *, single_game: bool) -> Tool:
    spec = binding.spec
    return Tool(
        name=spec.name,
        title=spec.title,
        description=tool_description(spec, single_game=single_game),
        input_schema=binding.arguments.model_json_schema(),
        output_schema=binding.output.model_json_schema(),
        annotations=ToolAnnotations(
            title=spec.title,
            read_only_hint=spec.read_only,
            destructive_hint=spec.destructive,
            idempotent_hint=spec.idempotent,
            open_world_hint=False,
        ),
    )


def _error(message: str) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=message)], is_error=True)


def _success(output: _Output) -> CallToolResult:
    """A frase pronta e, para clientes que só leem ``content``, os dados em JSON à parte."""
    data = output.model_dump(mode="json")
    rest = {key: value for key, value in data.items() if key != "message"}
    return CallToolResult(
        content=[
            TextContent(type="text", text=output.message),
            TextContent(type="text", text=json.dumps(rest, ensure_ascii=False)),
        ],
        structured_content=data,
    )


class MuseTools:
    """Atende ``tools/list`` e ``tools/call``."""

    def __init__(
        self,
        gamification: GamificationPort,
        authority: TokenAuthority,
        events: EventosPort,
        clock: RelogioPort,
        limiter: RateLimiter,
        challenges: ChallengePort | None = None,
        *,
        single_game: bool = False,
        tasks: TaskPort | None = None,
        summary: SummaryPort | None = None,
    ) -> None:
        self._single_game = single_game
        self._gamification = gamification
        self._authority = authority
        self._events = events
        self._clock = clock
        self._limiter = limiter
        # Sem a porta, as ferramentas dela não existem.
        extra = () if tasks is None else _task_bindings(tasks)
        if challenges is not None:
            extra += _challenge_bindings(challenges)
        self._summary = summary
        if summary is not None:
            extra += (_summary_binding(summary),)
        self._bindings = {binding.spec.name: binding for binding in _BINDINGS + extra}

    async def list_tools(
        self, _ctx: ServerRequestContext[None, object], _params: PaginatedRequestParams | None
    ) -> ListToolsResult:
        bindings = list(self._bindings.values())
        if not all(binding.allowed_for(None) for binding in bindings):
            user = await self._current_user()
            bindings = [binding for binding in bindings if binding.allowed_for(user)]
        tools = [_describe(binding, single_game=self._single_game) for binding in bindings]
        return ListToolsResult(tools=tools)

    async def _current_user(self) -> MuseUser | None:
        """Na dúvida, ninguém: as ferramentas que pedem aceite não aparecem."""
        access = get_access_token()
        if access is None:
            return None
        try:
            return await self._authority.user_for_token(access.token)
        except Exception as error:
            _log.error("muse.auth_failed", tipo=type(error).__name__)
            return None

    async def call_tool(
        self, _ctx: ServerRequestContext[None, object], params: CallToolRequestParams
    ) -> CallToolResult:
        access = get_access_token()
        if access is None:
            return _error(UNAUTHORIZED_MESSAGE)
        # O limite vem antes de tudo: a chamada recusada não lê nem grava nada.
        if not self._limiter.allow(access.token):
            return _error(RATE_LIMITED_MESSAGE)
        binding = self._bindings.get(params.name)
        if binding is None:
            return _error(UNKNOWN_TOOL_MESSAGE)
        try:
            user = await self._authority.user_for_token(access.token)
        except Exception as error:
            _log.error("muse.auth_failed", tipo=type(error).__name__)
            return _error(FAILURE_MESSAGE)
        if user is None:
            return _error(UNAUTHORIZED_MESSAGE)
        result, response = await self._run(binding, user, access.scopes, params)
        await record_usage(self._events, self._clock, user.user_id, binding.spec.name, result)
        return response

    async def _run(
        self,
        binding: _Binding,
        user: MuseUser,
        scopes: list[str],
        params: CallToolRequestParams,
    ) -> tuple[ToolResult, CallToolResult]:
        if binding.spec.scope not in scopes:
            return ToolResult.FORBIDDEN, _error(FORBIDDEN_MESSAGE)
        # Antes dos argumentos: a recusa não diz nada sobre desafio nenhum.
        if binding.needs_challenge_consent and not user.challenges_consented:
            return ToolResult.FORBIDDEN, _error(OLD_CONSENT_MESSAGE)
        if binding.needs_task_consent and not user.tasks_consented:
            return ToolResult.FORBIDDEN, _error(OLD_TASK_CONSENT_MESSAGE)
        if binding.needs_change_consent and not user.task_changes_consented:
            return ToolResult.FORBIDDEN, _error(OLD_CHANGE_CONSENT_MESSAGE)
        try:
            arguments = binding.arguments.model_validate(params.arguments or {})
        except ValidationError:
            return ToolResult.INVALID_ARGUMENTS, _error(INVALID_ARGUMENTS_MESSAGE)
        try:
            output = await binding.run(self._gamification, user, arguments)
        except Exception as error:
            # Só o tipo: o texto da exceção pode trazer conteúdo da tarefa.
            _log.error("muse.tool_failed", acao=binding.spec.name, tipo=type(error).__name__)
            return ToolResult.ERROR, _error(FAILURE_MESSAGE)
        return ToolResult.OK, _success(await self._with_question(binding, user, output))

    async def _with_question(self, binding: _Binding, user: MuseUser, output: _Output) -> _Output:
        """A pergunta do resumo vai junto da primeira resposta; falhar não derruba a chamada."""
        if self._summary is None or binding.spec is SET_DAILY_SUMMARY:
            return output
        try:
            question = await self._summary.question(user)
        except Exception as error:
            _log.error("muse.summary_question_failed", tipo=type(error).__name__)
            return output
        if question is None:
            return output
        return output.model_copy(update={"message": f"{output.message}\n\n{question}"})


class _Verifier:
    def __init__(self, authority: TokenAuthority) -> None:
        self._authority = authority

    async def verify_token(self, token: str) -> AccessToken | None:
        return await self._authority.load_access_token(token)


def build_mcp_app(
    config: MuseConfig, tools: MuseTools, authority: TokenAuthority
) -> tuple[Server[None], Starlette]:
    """App do SDK com ``/muse/mcp`` e os metadados do recurso protegido.

    Quem hospeda precisa rodar ``server.session_manager.run()`` durante a vida da aplicação.
    """
    server: Server[None] = Server(
        "tehia", on_list_tools=tools.list_tools, on_call_tool=tools.call_tool
    )
    policy = HostPolicy.from_base_url(config.base_url)
    app = server.streamable_http_app(
        streamable_http_path=MCP_PATH,
        stateless_http=True,
        json_response=True,
        max_request_body_size=_MAX_BODY_BYTES,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=list(policy.hosts),
            allowed_origins=list(policy.origins),
        ),
        auth=AuthSettings(
            issuer_url=AnyHttpUrl(config.issuer_url),
            resource_server_url=AnyHttpUrl(config.mcp_url),
            required_scopes=[SCOPE_READ],
            scopes_supported=list(ALL_SCOPES),
            validate_token_resource=True,
        ),
        token_verifier=_Verifier(authority),
    )
    return server, app
