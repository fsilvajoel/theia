"""Monta a API web e liga as portas dela ao Postgres e ao SMTP."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID

import structlog
from fastapi import FastAPI
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.daily_goal import SqlDailyGoal
from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.resumo import SqlSummaryPreference
from tehia.adaptadores.configuracao.web import WebConfig, fixed_login
from tehia.adaptadores.email.smtp import SmtpEmail
from tehia.adaptadores.relogio.sistema import RelogioSistema
from tehia.apps.api.conclusao import CompletionResult, complete_task
from tehia.apps.worker.charges import build_charging
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.apps.worker.whatsapp_link import build_whatsapp_linking
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    Origem,
    StatusTarefa,
    TarefaId,
)
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.cards.infra.challenge_renderer import ChallengeCardRenderer
from tehia.modulos.contas.casos_de_uso.access import AccessService
from tehia.modulos.contas.infra.repository import SqlAccessRepository
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.modulos.salas.infra.notices import SqlNoticeRepository
from tehia.modulos.salas.infra.repository import SqlRoomRepository
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.resultado import Ok

from . import (
    rotas_acesso,
    rotas_avisos,
    rotas_cartao,
    rotas_conta,
    rotas_desafios,
    rotas_salas,
    rotas_tarefas,
    rotas_whatsapp,
)
from .contratos import TaskItem, WebDependencies, WebNoticeSwitch, WebTasks, WebWork
from .seguranca import WebContext, install_security

_log = structlog.get_logger(__name__)


class SqlWebTasks(WebTasks):
    def __init__(self, session: AsyncSession, *, task_times: bool = False) -> None:
        self._session = session
        self._task_times = task_times
        self._repository = RepositorioTarefasSQL(session)

    async def pending(self, user_id: UsuarioId) -> list[TaskItem]:
        tasks = await self._repository.listar_pendentes(user_id)
        return [self._item(task.id, task.texto, task.quando, task.peso) for task in tasks]

    async def done_since(self, user_id: UsuarioId, since: datetime) -> list[TaskItem]:
        found = await self._session.execute(
            select(TarefaModelo.id, TarefaModelo.texto, TarefaModelo.quando, TarefaModelo.peso)
            .where(
                TarefaModelo.usuario_id == user_id,
                TarefaModelo.status == StatusTarefa.FEITA.value,
                TarefaModelo.concluida_em >= since,
            )
            .order_by(TarefaModelo.concluida_em, TarefaModelo.id)
        )
        return [self._item(row.id, row.texto, row.quando, row.peso) for row in found]

    async def pending_count(self, user_id: UsuarioId) -> int:
        # Trava própria até o commit: criações simultâneas não passam juntas pelo teto.
        await self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtextextended(f"web-tasks:{user_id}", 0)))
        )
        count = await self._session.scalar(
            select(func.count())
            .select_from(TarefaModelo)
            .where(
                TarefaModelo.usuario_id == user_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
            )
        )
        return count or 0

    async def create(
        self,
        user_id: UsuarioId,
        text: str,
        now: datetime,
        due: datetime | None = None,
        weight: PesoTarefa = PesoTarefa.MEDIA,
    ) -> TaskItem:
        new = NovaTarefa(texto=text, origem=Origem.WEB, peso=weight, quando=due)
        (task,) = await self._repository.criar(user_id, [new], now)
        return self._item(task.id, task.texto, task.quando, task.peso)

    async def set_weight(self, user_id: UsuarioId, task_id: UUID, weight: PesoTarefa) -> bool:
        changed = await self._session.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.id == task_id,
                TarefaModelo.usuario_id == user_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
            )
            .values(peso=int(weight))
            .returning(TarefaModelo.id)
        )
        return changed.scalar_one_or_none() is not None

    async def discard_pending(self, user_id: UsuarioId, task_id: UUID) -> bool:
        return await self._repository.discard_pending(user_id, TarefaId(task_id))

    def _item(self, task_id: UUID, text: str, due: datetime | None, weight: int) -> TaskItem:
        return TaskItem(
            id=task_id,
            text=text,
            due=due if self._task_times else None,
            weight=PesoTarefa(weight),
        )


class SqlWebNoticeSwitch(WebNoticeSwitch):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def state(self, user_id: UsuarioId) -> tuple[bool, bool]:
        found = await self._session.execute(
            select(UsuarioModelo.telefone, UsuarioModelo.aviso_web_desde).where(
                UsuarioModelo.id == user_id
            )
        )
        row = found.one_or_none()
        if row is None:
            return False, False
        linked = row.telefone is not None
        return linked, linked and row.aviso_web_desde is not None

    async def turn(self, user_id: UsuarioId, on: bool, now: datetime) -> bool:
        if on and not (await self.state(user_id))[0]:
            return False
        # Ligar de novo não muda a data: tarefas já criadas seguem valendo.
        since = func.coalesce(UsuarioModelo.aviso_web_desde, now) if on else None
        await self._session.execute(
            update(UsuarioModelo).where(UsuarioModelo.id == user_id).values(aviso_web_desde=since)
        )
        return True


def web_dependencies(settings: Settings, config: WebConfig, engine: AsyncEngine) -> WebDependencies:
    clock = RelogioSistema()
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    @asynccontextmanager
    async def scope() -> AsyncIterator[WebWork]:
        async with sessions() as session, session.begin():

            async def lock_account(user_id: UsuarioId) -> bool:
                # FOR SHARE: o APAGAR (FOR UPDATE) espera o commit.
                found = await session.execute(
                    select(UsuarioModelo.id)
                    .where(UsuarioModelo.id == user_id)
                    .with_for_update(read=True)
                )
                return found.scalar_one_or_none() is not None

            async def lock_account_for_write(user_id: UsuarioId) -> bool:
                # FOR NO KEY UPDATE: quem vai gravar na linha entra na fila já aqui;
                # dois FOR SHARE seguidos de UPDATE se travariam um ao outro.
                found = await session.execute(
                    select(UsuarioModelo.id)
                    .where(UsuarioModelo.id == user_id)
                    .with_for_update(key_share=True)
                )
                return found.scalar_one_or_none() is not None

            yield WebWork(
                access=AccessService(SqlAccessRepository(session), config.secret),
                guilds=GuildService(SqlGuildRepository(session)),
                tasks=SqlWebTasks(session, task_times=settings.AVISOS_WEB_ATIVOS),
                days=SqlActiveDays(session),
                challenges=SqlChallengeRepository(session),
                rooms=SqlRoomRepository(session),
                notices=SqlNoticeRepository(session),
                events=EventosSQL(session),
                lock_account=lock_account,
                lock_account_for_write=lock_account_for_write,
                whatsapp=build_whatsapp_linking(session, config.secret),
                summary=SqlSummaryPreference(session),
                daily_goals=SqlDailyGoal(session),
                notice_switch=SqlWebNoticeSwitch(session),
            )

    async def complete(user_id: UsuarioId, timezone: str, task_id: UUID) -> CompletionResult:
        return await complete_task(engine, clock, user_id, timezone, task_id, source="web")

    async def delete_user(user_id: UsuarioId) -> bool:
        async with sessions() as session:
            erase = montar_apagar_dados(
                session, erase_channel_copies=settings.EVOLUTION_LIMPEZA_ATIVA
            )
            result = await erase(user_id, require_account=True)
        return isinstance(result, Ok)

    password = settings.SMTP_SENHA.get_secret_value() if settings.SMTP_SENHA else ""
    return WebDependencies(
        scope=scope,
        email=SmtpEmail(
            settings.SMTP_HOST,
            settings.SMTP_PORTA,
            settings.EMAIL_REMETENTE,
            username=settings.SMTP_USUARIO,
            password=password,
            use_tls=settings.SMTP_TLS,
        ),
        clock=clock,
        complete_task=complete,
        delete_user=delete_user,
        challenge_router=rotas_desafios.router,
        room_router=rotas_salas.router,
        rooms_enabled=settings.SALAS_ATIVAS,
        whatsapp_router=rotas_whatsapp.router,
        whatsapp_number="".join(c for c in settings.NUMERO_TEHIA if c.isdigit()) or None,
        card_router=rotas_cartao.router,
        card_renderer=ChallengeCardRenderer(),
        card_site=settings.RETROSPECTIVA_SITE.strip() or None,
        charging=build_charging(settings, sessions, clock),
        summary_enabled=settings.JOGO_UNICO_ATIVO and settings.FECHAMENTO_ATIVO,
        web_notice_router=rotas_avisos.router,
        task_times=settings.AVISOS_WEB_ATIVOS,
        daily_goal_enabled=settings.META_DIARIA_ATIVA and settings.JOGO_UNICO_ATIVO,
    )


def mount_web(app: FastAPI, settings: Settings, config: WebConfig, deps: WebDependencies) -> None:
    context = WebContext(
        config,
        deps,
        Textos.carregar(),
        settings.WEB_CABECALHO_IP.strip(),
        email_link_enabled=settings.email_delivery_active,
        fixed_login=fixed_login(settings),
    )
    app.state.web = context
    if context.secure and not context.ip_header:
        # Publicado sem o cabeçalho da borda: só os tetos global e por e-mail valem.
        _log.warning("web.ip_limit_disabled")
    install_security(app, context.base_url)
    for router in (rotas_acesso.router, rotas_conta.router, rotas_tarefas.router):
        app.include_router(router)
    if context.fixed_login is not None:
        app.include_router(rotas_acesso.password_router)
    if settings.DESAFIOS_ATIVOS and deps.challenge_router is not None:
        app.include_router(deps.challenge_router)
    if settings.SALAS_ATIVAS and deps.room_router is not None:
        app.include_router(deps.room_router)
    if settings.RETROSPECTIVA_ATIVA and deps.card_router is not None:
        app.include_router(deps.card_router)
    if settings.LIGAR_WHATSAPP_ATIVO and deps.whatsapp_router is not None:
        app.include_router(deps.whatsapp_router)
    if settings.AVISOS_WEB_ATIVOS and deps.web_notice_router is not None:
        app.include_router(deps.web_notice_router)
