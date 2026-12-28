"""Portas, dependências e corpos JSON da API web."""

from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from tehia.apps.api.conclusao import CompletionResult
from tehia.modulos.contas.dominio.access import WebSession
from tehia.modulos.desafios.providers.repository import ChallengeRepository
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.portas.email import EmailPort
from tehia.shared.portas.eventos import EventosPort
from tehia.shared.portas.relogio import RelogioPort


class AccessPort(Protocol):
    """O que as rotas usam do ``AccessService``."""

    async def request_link(self, email: str, now: datetime) -> str | None: ...

    async def confirm(self, token: str, now: datetime) -> str | None: ...

    async def session(self, token: str, now: datetime) -> WebSession | None: ...

    async def sign_out(self, token: str) -> None: ...

    async def sign_out_everywhere(self, user_id: UsuarioId) -> None: ...

    async def complete_registration(self, user_id: UsuarioId, now: datetime) -> None: ...

    async def email_of(self, user_id: UsuarioId) -> str | None: ...


class TaskItem(BaseModel):
    id: UUID
    text: str


class WebTasks(Protocol):
    """Tarefas da própria pessoa, como a web as vê."""

    async def pending(self, user_id: UsuarioId) -> list[TaskItem]: ...

    async def done_since(self, user_id: UsuarioId, since: datetime) -> list[TaskItem]: ...

    async def create(self, user_id: UsuarioId, text: str, now: datetime) -> TaskItem: ...

    async def discard_pending(self, user_id: UsuarioId, task_id: UUID) -> bool:
        """``False`` se a tarefa não é da pessoa ou não está pendente."""
        ...


@dataclass(frozen=True, slots=True)
class WebWork:
    """Uma transação: tudo aqui é confirmado junto ao sair do escopo."""

    access: AccessPort
    guilds: GuildService
    tasks: WebTasks
    days: ActiveDaysPort
    challenges: ChallengeRepository
    events: EventosPort
    lock_account: Callable[[UsuarioId], Awaitable[bool]]
    """Segura o ``APAGAR`` até o commit; ``False`` se a conta já não existe."""


WebScope = Callable[[], AbstractAsyncContextManager[WebWork]]


@dataclass(frozen=True, slots=True)
class WebDependencies:
    """O que a API web usa de fora; os testes trocam por fakes."""

    scope: WebScope
    email: EmailPort
    clock: RelogioPort
    complete_task: Callable[[UsuarioId, str, UUID], Awaitable[CompletionResult]]
    """Pessoa, fuso e tarefa; abre a própria transação."""
    delete_user: Callable[[UsuarioId], Awaitable[None]]
    challenge_router: APIRouter | None = None
    """Rotas de desafios; só são montadas com ``DESAFIOS_ATIVOS``."""


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class LoginInput(_Input):
    email: str
    next: str | None = None


class ConfirmInput(_Input):
    token: str


class RegistrationInput(_Input):
    adult: Literal[True]
    terms: Literal[True]
    nickname: str


class NicknameInput(_Input):
    nickname: str


class DeleteInput(_Input):
    confirm: Literal["APAGAR"]


class TaskInput(_Input):
    text: str


class Me(BaseModel):
    nickname: str | None
    email: str
    registered: bool


class TaskList(BaseModel):
    pending: list[TaskItem]
    done_today: list[TaskItem]


class CompletionOutput(BaseModel):
    celebration: str
    active_days: int
    streak: int


class ProgressOutput(BaseModel):
    active_days: int
    active_last_30: int
    streak: int
    active_today: bool


class ChallengeInput(_Input):
    topic: str
    duration: int
    starts_on: str


class RepeatInput(_Input):
    starts_on: str


class InviteInput(_Input):
    token: str


class DayInput(_Input):
    day: str


class ReactionInput(_Input):
    mark_id: UUID
    on: bool


class RemoveInput(_Input):
    nickname: str


class IdOutput(BaseModel):
    id: UUID


class InviteLink(BaseModel):
    url: str
