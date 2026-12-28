"""Demonstração do produto sem esperar os dias passarem.

Uso: ``python -m tehia.apps.worker.demo {preparar|disparar|limpar} --telefone <n>``.
Exige ``DEMO_ATIVA=true`` e só age na pessoa do telefone informado: os jobs do
worker são reaproveitados com a lista de participantes filtrada. Não cria cadastro
nem consentimento.
"""

import argparse
import asyncio
import sys
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta
from enum import StrEnum
from typing import Final, Protocol
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.dominio.guild import Guild
from tehia.settings import Settings
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Resultado

from .cards import DayCards, OpenCardScope
from .checkin import AbrirEscopoCheckin, Convidado, ConvidadosPort, EnvioCheckin
from .demo_data import (
    DemoPlan,
    GuildPlan,
    build_guild_plan,
    build_plan,
    challenge_start,
)
from .fechamento import (
    AbrirEscopo,
    CalendarioDesafioFixo,
    FechamentoNoturno,
    Participante,
    ParticipantesPort,
)

# Chaves de registro que os efeitos de um toque agendado podem ter marcado.
_EFFECTS_PER_EVENT: Final = 12


class DemoError(Exception):
    """Recusa com mensagem pronta para quem está apresentando."""


class Event(StrEnum):
    CHECKIN = "checkin"
    REMINDER = "lembrete"
    SUMMARY = "resumo"
    CARD = "card"


@dataclass(frozen=True, slots=True)
class Account:
    id: UsuarioId
    phone: str
    status: str
    zone: str
    checkin_time: time | None

    def __repr__(self) -> str:
        return f"Account(id={self.id}, status={self.status!r})"


class DemoStore(Protocol):
    """Acesso aos dados de uma única pessoa; cada método faz o próprio commit."""

    async def list_accounts(self) -> list[Account]: ...

    async def has_real_points(self, user_id: UsuarioId) -> bool:
        """Pontos de tarefas que não são da demonstração."""
        ...

    async def has_demo_data(self, user_id: UsuarioId) -> bool: ...

    async def seed(self, user_id: UsuarioId, plan: DemoPlan) -> None: ...

    async def clear(self, user_id: UsuarioId) -> bool:
        """Remove o que ``seed`` criou; False se não havia nada."""
        ...

    async def has_guild_room(self, user_id: UsuarioId) -> bool:
        """Se a guilda de exemplo já é da pessoa ou ainda cabe mais uma."""
        ...

    async def seed_guild(self, user_id: UsuarioId, plan: GuildPlan) -> Guild:
        """Cria ou completa a guilda de exemplo; o código e o token se mantêm."""
        ...

    async def clear_guild(self, user_id: UsuarioId) -> bool:
        """Remove o que ``seed_guild`` criou; False se não havia nada."""
        ...

    async def prepare_reminder(self, user_id: UsuarioId) -> UUID | None:
        """Escolhe uma tarefa da demonstração e zera os toques dela."""
        ...

    async def release_marks(self, keys: Sequence[str]) -> None: ...

    async def release_summary(self, user_id: UsuarioId, day: str) -> None: ...

    async def delete_card(self, user_id: UsuarioId) -> None: ...


@dataclass(frozen=True, slots=True)
class DemoPorts:
    """O mesmo que o worker usa, mais o acesso aos dados da demonstração."""

    store: DemoStore
    canal: CanalPort
    textos: Textos
    config: LeituraConfiguracaoPort
    relogio: RelogioPort
    fila: FilaPort
    guests: ConvidadosPort
    checkin_scopes: Callable[[LeituraConfiguracaoPort], AbrirEscopoCheckin]
    participants: ParticipantesPort
    closing_scopes: Callable[[RelogioPort], AbrirEscopo]
    enrolled: ParticipantesPort
    card_scopes: Callable[[RelogioPort, LeituraConfiguracaoPort], OpenCardScope]
    process: Callable[[EventoProativo], Awaitable[Resultado[None, list[Erro]]]]


@dataclass(frozen=True, slots=True)
class FixedClock:
    instant: datetime

    def agora(self) -> datetime:
        return self.instant


@dataclass(frozen=True, slots=True)
class DemoConfig:
    """Liga fechamento e card só neste processo; o resto vem do ambiente."""

    base: LeituraConfiguracaoPort
    challenge_start_iso: str

    def get(self, chave: str) -> str | None:
        if chave == "cards_ativos" and self.base.get("jogo_unico_ativo") == "true":
            return "false"
        if chave in {"fechamento_ativo", "cards_ativos"}:
            return "true"
        if chave == "desafio_inicio":
            return self.challenge_start_iso
        return self.base.get(chave)


@dataclass(frozen=True, slots=True)
class OnlyGuest(ConvidadosPort):
    base: ConvidadosPort
    user_id: UsuarioId

    async def listar_ativos(self) -> list[Convidado]:
        # Consentimento "antigo" só em memória: cadastro feito hoje, depois do horário,
        # não pode impedir a demonstração.
        return [
            replace(g, consentiu_em=g.consentiu_em - timedelta(days=1))
            for g in await self.base.listar_ativos()
            if g.id == self.user_id
        ]

    async def continua_ativo(self, usuario_id: UsuarioId) -> bool:
        return usuario_id == self.user_id and await self.base.continua_ativo(usuario_id)


@dataclass(frozen=True, slots=True)
class OnlyParticipant(ParticipantesPort):
    base: ParticipantesPort
    user_id: UsuarioId
    since: datetime
    """Cadastro "antigo" só em memória, para o dia 7 valer para quem entrou hoje."""

    async def listar_ativos(self) -> list[Participante]:
        return [
            replace(p, criado_em=min(p.criado_em, self.since))
            for p in await self.base.listar_ativos()
            if p.id == self.user_id
        ]


def _digits(phone: str) -> str:
    return "".join(c for c in phone.split("@")[0] if c.isdigit())


async def find_account(store: DemoStore, phone: str) -> Account:
    wanted = _digits(phone)
    found = [a for a in await store.list_accounts() if wanted and _digits(a.phone) == wanted]
    if len(found) != 1:
        raise DemoError("Telefone não encontrado. Faça o cadastro pelo WhatsApp antes.")
    if found[0].status != "ativo":
        raise DemoError("O cadastro não está ativo. Conclua-o (ou envie VOLTAR) antes.")
    return found[0]


async def prepare(ports: DemoPorts, account: Account) -> str:
    if await ports.store.has_real_points(account.id):
        raise DemoError("Esta conta já tem pontos de uso real. Use uma conta só de demonstração.")
    if not await ports.store.has_guild_room(account.id):
        raise DemoError("A conta já está no limite de guildas. Saia de uma (SAIR) antes.")
    await ports.store.clear(account.id)
    now = ports.relogio.agora()
    plan = build_plan(account.id, account.zone, now)
    await ports.store.seed(account.id, plan)
    guild = await ports.store.seed_guild(
        account.id, build_guild_plan(account.id, account.zone, now)
    )
    return (
        f"Pronto: tarefas de hoje, meta {plan.days[-1].meta}, 7 dias de desafio "
        f"e sequência de {plan.sequence.atual} dias.\n"
        f"Guilda de exemplo: código {guild.code}, página /g/{guild.token}"
    )


async def clear(ports: DemoPorts, account: Account) -> str:
    removed_data = await ports.store.clear(account.id)
    removed_guild = await ports.store.clear_guild(account.id)
    if removed_data or removed_guild:
        return "Dados de demonstração removidos."
    return "Nada de demonstração para remover."


async def dispatch(ports: DemoPorts, account: Account, event: Event) -> str:
    if event is Event.CHECKIN:
        return await _checkin(ports, account)
    if not await ports.store.has_demo_data(account.id):
        raise DemoError("Rode `preparar` antes.")
    if event is Event.REMINDER:
        return await _reminder(ports, account)
    return await _closing(ports, account, event)


async def _checkin(ports: DemoPorts, account: Account) -> str:
    if account.checkin_time is None:
        raise DemoError("A conta não tem horário de check-in.")
    zone = ZoneInfo(account.zone)
    day = ports.relogio.agora().astimezone(zone).date()
    clock = FixedClock(datetime.combine(day, account.checkin_time, tzinfo=zone))
    await ports.store.release_marks([f"checkin:{account.id}:{day.isoformat()}"])
    report = await EnvioCheckin(
        participantes=OnlyGuest(ports.guests, account.id),
        abrir_escopo=ports.checkin_scopes(ports.config),
        canal=ports.canal,
        textos=ports.textos,
        relogio=clock,
    ).executar()
    return _report(report.enviados, report.falhas, "Check-in")


async def _closing(ports: DemoPorts, account: Account, event: Event) -> str:
    """Resumo e card de ontem (dia 7), com o relógio logo depois do corte das 23h55."""
    zone = ZoneInfo(account.zone)
    today = ports.relogio.agora().astimezone(zone).date()
    yesterday = today - timedelta(days=1)
    clock = FixedClock(datetime.combine(today, time(0, 0), tzinfo=zone))
    start = challenge_start(today)
    config = DemoConfig(ports.config, start.isoformat())
    since = datetime.combine(start, time(0, 0), tzinfo=zone)
    calendar = CalendarioDesafioFixo(config)
    if event is Event.SUMMARY:
        await ports.store.release_summary(account.id, yesterday.isoformat())
        summary = await FechamentoNoturno(
            participantes=OnlyParticipant(ports.participants, account.id, since),
            abrir_escopo=ports.closing_scopes(clock),
            calendario=calendar,
            canal=ports.canal,
            textos=ports.textos,
            relogio=clock,
            config=config,
        ).executar()
        return _report(summary.enviados, summary.falhas, "Resumo")
    await ports.store.delete_card(account.id)
    cards = await DayCards(
        participants=OnlyParticipant(ports.enrolled, account.id, since),
        open_scope=ports.card_scopes(clock, config),
        calendar=calendar,
        canal=ports.canal,
        textos=ports.textos,
        relogio=clock,
        config=config,
    ).run()
    return _report(cards.sent, cards.failures, "Card (exige inscrição na turma)")


def _report(sent: int, failures: int, what: str) -> str:
    if sent != 1 or failures:
        raise DemoError(f"{what}: nada foi enviado. Veja o log e o canal.")
    return f"{what}: enviado."


async def _reminder(ports: DemoPorts, account: Account) -> str:
    task_id = await ports.store.prepare_reminder(account.id)
    if task_id is None:
        raise DemoError("Não há tarefa de demonstração. Rode `preparar` antes.")
    # Toques agendados numa rodada anterior: cancela e libera para poderem repetir.
    keys = [f"lembrete.{task_id}.{t}{s}" for t in (2, 3) for s in ("", ".adiado")]
    for key in keys:
        if isinstance(await ports.fila.cancelar(key), Err):
            raise DemoError("Não foi possível cancelar os toques anteriores.")
    await ports.store.release_marks(
        [f"{key}:{i}" for key in keys for i in ("entrada", *range(_EFFECTS_PER_EVENT))]
    )
    result = await ports.process(
        EventoProativo(
            id_evento=f"demo.{uuid4()}",
            usuario_id=account.id,
            fluxo="lembrete",
            tipo="lembrete.toque",
            dados={"tarefa_id": str(task_id), "toque": 1},
            disparado_em=ports.relogio.agora(),
        )
    )
    if isinstance(result, Err):
        raise DemoError("Lembrete: o motor recusou o evento. Veja o log.")
    return "Lembrete: disparado."


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m tehia.apps.worker.demo")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("preparar", "disparar", "limpar"):
        command = commands.add_parser(name)
        command.add_argument("--telefone", required=True)
        if name == "disparar":
            command.add_argument("--evento", required=True, choices=[e.value for e in Event])
    return parser.parse_args(argv)


async def run(args: argparse.Namespace, ports: DemoPorts) -> str:
    account = await find_account(ports.store, str(args.telefone))
    if args.command == "preparar":
        return await prepare(ports, account)
    if args.command == "limpar":
        return await clear(ports, account)
    return await dispatch(ports, account, Event(str(args.evento)))


def main(argv: Sequence[str] | None = None, settings: Settings | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    loaded = settings if settings is not None else Settings()
    if not loaded.DEMO_ATIVA:
        sys.stderr.write("Recusado: defina DEMO_ATIVA=true para usar a demonstração.\n")
        return 2
    # Só aqui: os adaptadores reais não entram nos testes nem antes da trava.
    from .demo_sql import open_ports

    async def execute() -> str:
        async with open_ports(loaded) as ports:
            return await run(args, ports)

    try:
        sys.stdout.write(f"{asyncio.run(execute())}\n")
    except DemoError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
