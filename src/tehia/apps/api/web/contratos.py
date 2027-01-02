"""Portas, dependências e corpos JSON da API web."""

from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import date, datetime
from datetime import time as ClockTime
from typing import Annotated, Literal, Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, SecretStr

from tehia.apps.api.conclusao import CompletionResult
from tehia.apps.worker.charges import Charging
from tehia.modulos.contas.dominio.access import WebSession
from tehia.modulos.contas.dominio.whatsapp_link import (
    ConfirmStatus,
    IssueResult,
    LinkState,
    LinkView,
)
from tehia.modulos.desafios.casos_de_uso.view import ChallengeSummary
from tehia.modulos.desafios.providers.repository import ChallengeRepository
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.salas.casos_de_uso.rooms import RoomPerson
from tehia.modulos.salas.providers.repository import NoticeRepository, RoomRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.challenge_card import ChallengeCardRendererPort
from tehia.shared.portas.daily_goal import DailyGoalPort
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.portas.email import EmailPort
from tehia.shared.portas.eventos import EventosPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.resumo import SummaryPreferencePort


class AccessPort(Protocol):
    """O que as rotas usam do ``AccessService``."""

    async def request_link(self, email: str, now: datetime) -> str | None: ...

    async def confirm(self, token: str, now: datetime) -> str | None: ...

    async def sign_in(self, email: str, now: datetime) -> str: ...

    async def session(self, token: str, now: datetime) -> WebSession | None: ...

    async def sign_out(self, token: str) -> None: ...

    async def sign_out_everywhere(self, user_id: UsuarioId) -> None: ...

    async def complete_registration(
        self, user_id: UsuarioId, now: datetime, timezone: str | None = None
    ) -> None: ...

    async def email_of(self, user_id: UsuarioId) -> str | None: ...


class WebWhatsapp(Protocol):
    """O que as rotas usam do ``WhatsappLinking``."""

    async def status(self, user_id: UsuarioId, now: datetime) -> LinkView: ...

    async def issue(self, user_id: UsuarioId, now: datetime) -> IssueResult: ...

    async def confirm(
        self, user_id: UsuarioId, expires_at: datetime, now: datetime
    ) -> ConfirmStatus: ...

    async def cancel(self, user_id: UsuarioId) -> None: ...

    async def unlink(self, user_id: UsuarioId) -> bool: ...


class TaskItem(BaseModel):
    id: UUID
    text: str
    weight: PesoTarefa = PesoTarefa.MEDIA
    due: datetime | None = None
    """Só preenchido com ``AVISOS_WEB_ATIVOS``."""


class WebTasks(Protocol):
    """Tarefas da própria pessoa, como a web as vê."""

    async def pending(self, user_id: UsuarioId) -> list[TaskItem]: ...

    async def done_since(self, user_id: UsuarioId, since: datetime) -> list[TaskItem]: ...

    async def pending_count(self, user_id: UsuarioId) -> int:
        """Quantas estão pendentes; segura outras criações da pessoa até o commit."""
        ...

    async def create(
        self,
        user_id: UsuarioId,
        text: str,
        now: datetime,
        due: datetime | None = None,
        weight: PesoTarefa = PesoTarefa.MEDIA,
    ) -> TaskItem: ...

    async def set_weight(self, user_id: UsuarioId, task_id: UUID, weight: PesoTarefa) -> bool:
        """``False`` se a tarefa não é da pessoa ou não está pendente."""
        ...

    async def discard_pending(self, user_id: UsuarioId, task_id: UUID) -> bool:
        """``False`` se a tarefa não é da pessoa ou não está pendente."""
        ...


class WebNoticeSwitch(Protocol):
    """A chave dos avisos no WhatsApp das tarefas da web."""

    async def state(self, user_id: UsuarioId) -> tuple[bool, bool]:
        """``(número ligado, avisos ligados)``."""
        ...

    async def turn(self, user_id: UsuarioId, on: bool, now: datetime) -> bool:
        """``False`` ao ligar sem número ligado."""
        ...


@dataclass(frozen=True, slots=True)
class WebWork:
    """Uma transação: tudo aqui é confirmado junto ao sair do escopo."""

    access: AccessPort
    guilds: GuildService
    tasks: WebTasks
    days: ActiveDaysPort
    challenges: ChallengeRepository
    rooms: RoomRepository
    notices: NoticeRepository
    events: EventosPort
    lock_account: Callable[[UsuarioId], Awaitable[bool]]
    """Segura o ``APAGAR`` até o commit; ``False`` se a conta já não existe."""
    lock_account_for_write: Callable[[UsuarioId], Awaitable[bool]]
    """Como ``lock_account``, para quem vai alterar a própria conta na transação."""
    whatsapp: WebWhatsapp | None = None
    """Não chame ``lock_account`` antes de ``confirm``: ele trava as duas contas na ordem."""
    summary: SummaryPreferencePort | None = None
    daily_goals: DailyGoalPort | None = None
    notice_switch: WebNoticeSwitch | None = None


WebScope = Callable[[], AbstractAsyncContextManager[WebWork]]


@dataclass(frozen=True, slots=True)
class WebDependencies:
    """O que a API web usa de fora; os testes trocam por fakes."""

    scope: WebScope
    email: EmailPort
    clock: RelogioPort
    complete_task: Callable[[UsuarioId, str, UUID], Awaitable[CompletionResult]]
    """Pessoa, fuso e tarefa; abre a própria transação."""
    delete_user: Callable[[UsuarioId], Awaitable[bool]]
    """``False``: a conta já não existe (juntada a outra, por exemplo) e nada foi apagado."""
    challenge_router: APIRouter | None = None
    """Rotas de desafios; só são montadas com ``DESAFIOS_ATIVOS``."""
    room_router: APIRouter | None = None
    """Rotas de salas e avisos; só são montadas com ``SALAS_ATIVAS``."""
    whatsapp_router: APIRouter | None = None
    """Só montadas com ``LIGAR_WHATSAPP_ATIVO``."""
    whatsapp_number: str | None = None
    """Dígitos de ``NUMERO_TEHIA``, para o ``wa.me``."""
    card_router: APIRouter | None = None
    """Rotas do cartão da retrospectiva; só são montadas com ``RETROSPECTIVA_ATIVA``."""
    rooms_enabled: bool = False
    """``SALAS_ATIVAS``: os cartões da tela inicial dizem quem está focando."""
    card_renderer: ChallengeCardRendererPort | None = None
    card_site: str | None = None
    """``RETROSPECTIVA_SITE``: texto do rodapé do cartão."""
    charging: Charging | None = None
    """``None`` sem as credenciais do provedor."""
    summary_enabled: bool = False
    """Há resumo a desligar: jogo único com o fechamento ligado."""
    web_notice_router: APIRouter | None = None
    """Só montada com ``AVISOS_WEB_ATIVOS``."""
    task_times: bool = False
    """``AVISOS_WEB_ATIVOS``: a tarefa da web aceita horário."""
    daily_goal_enabled: bool = False
    """``META_DIARIA_ATIVA`` com o jogo único."""


def _encodable(value: str) -> str:
    """Recusa surrogate solto (U+D800 a U+DFFF): o JSON aceita, o UTF-8 não."""
    try:
        value.encode()
    except UnicodeEncodeError:
        raise ValueError("texto_invalido") from None
    return value


InputText = Annotated[str, AfterValidator(_encodable)]
"""Todo texto que chega de fora."""


def _encodable_secret(value: SecretStr) -> SecretStr:
    _encodable(value.get_secret_value())
    return value


InputSecret = Annotated[SecretStr, AfterValidator(_encodable_secret)]


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class LoginInput(_Input):
    email: InputText
    next: InputText | None = None


class PasswordLoginInput(_Input):
    email: InputText
    password: InputSecret


class LoginModes(BaseModel):
    """O que a tela de entrar oferece nesta instalação."""

    email_link: bool
    password: bool


class ConfirmInput(_Input):
    token: InputText


class RegistrationInput(_Input):
    adult: Literal[True]
    terms: Literal[True]
    nickname: InputText
    timezone: str | None = None
    """Nome IANA do navegador; desconhecido não é erro, só mantém o padrão."""


class NicknameInput(_Input):
    nickname: InputText


class DeleteInput(_Input):
    confirm: Literal["APAGAR"]


class TaskInput(_Input):
    text: InputText
    due: AwareDatetime | None = None
    weight: PesoTarefa = PesoTarefa.MEDIA


class WeightInput(_Input):
    weight: PesoTarefa


class WebNoticeState(BaseModel):
    linked: bool
    on: bool


class Me(BaseModel):
    nickname: str | None
    email: str
    registered: bool


class SummaryState(BaseModel):
    """``on``: a pessoa recebe o resumo do fim do dia."""

    on: bool
    time: str
    """``HH:MM``, no fuso da pessoa."""
    asked: bool
    """Já perguntado (ou já escolheu): o portal não pergunta de novo."""


class SummaryInput(_Input):
    """Só muda o que vier."""

    on: bool | None = None
    time: ClockTime | None = None
    asked: Literal[True] | None = None
    """A pergunta apareceu na tela."""


class DailyGoalState(BaseModel):
    goal: int | None
    """``None``: sem meta."""


class DailyGoalInput(_Input):
    goal: int | None


class TaskList(BaseModel):
    pending: list[TaskItem]
    done_today: list[TaskItem]


@dataclass(frozen=True, slots=True)
class HomeCard(ChallengeSummary):
    focusing: list[RoomPerson] | None
    """Quem está na sessão agora; ``None`` com as salas desligadas."""


class CompletionOutput(BaseModel):
    celebration: str
    active_days: int
    streak: int
    points_today: int = 0
    """Só para a própria pessoa, como os demais campos abaixo."""
    joker_held: bool = False
    rescued: bool = False


class ProgressOutput(BaseModel):
    active_days: int
    active_last_30: int
    streak: int
    active_today: bool
    points_today: int = 0
    joker_held: bool = False
    joker_available: bool = True
    rescuable: int = 0
    """Dias que uma tarefa de peso 3 ou mais traz de volta hoje."""


class MilestoneOutput(BaseModel):
    days: int
    reached: bool
    reached_on: date | None


class GameOutput(BaseModel):
    """Só dias e contagens da própria pessoa; nenhum texto de tarefa."""

    today: date
    active_days: int
    streak: int
    active_today: bool
    longest_streak: int
    milestones: list[MilestoneOutput]
    next_milestone: int | None
    history: list[date]
    """Dias ativos da janela recente, hoje incluído, em ordem crescente."""
    points_today: int = 0
    joker_held: bool = False
    joker_available: bool = True
    rescuable: int = 0


class ChallengeInput(_Input):
    topic: InputText
    duration: int
    starts_on: InputText


class RepeatInput(_Input):
    starts_on: InputText


class InviteInput(_Input):
    token: InputText


class DayInput(_Input):
    day: InputText


class ReactionInput(_Input):
    mark_id: UUID
    on: bool


class RemoveInput(_Input):
    nickname: InputText


class CardConsentInput(_Input):
    on: bool


class CardOutput(BaseModel):
    available: bool
    available_from: date
    text: str | None
    authorized: bool


class ChargeInput(_Input):
    document: SecretStr
    """CPF ou CNPJ; nunca gravado nem logado."""


class IdOutput(BaseModel):
    id: UUID


class InviteLink(BaseModel):
    url: str


class RoomEnterInput(_Input):
    mode: InputText = "neutro"


class RoomAnswerInput(_Input):
    answer: InputText


class RoomAnswerOutput(BaseModel):
    celebration: str
    active_days: int
    streak: int
    mark_day: date | None
    """Quando preenchido, o portal oferece "Marcar o dia" para esta data."""


class NoticeInput(_Input):
    on: bool


class UnsubscribeInput(_Input):
    token: InputText


class NoticeState(BaseModel):
    on: bool


class PendingLinkOutput(BaseModel):
    state: LinkState
    expires_at: datetime
    phone_suffix: str | None
    merges_accounts: bool


class WhatsappStatusOutput(BaseModel):
    linked: bool
    phone_suffix: str | None
    pending: PendingLinkOutput | None


class ConfirmLinkInput(_Input):
    expires_at: AwareDatetime
    """O ``pending.expires_at`` que a tela mostrou: identifica o código confirmado."""


class LinkCodeOutput(BaseModel):
    code: str
    message: str
    """O texto a enviar: ``LIGAR <código>``."""
    whatsapp_url: str | None
    """``https://wa.me/...`` com o texto pronto; ``None`` sem ``NUMERO_TEHIA``."""
    expires_at: datetime
