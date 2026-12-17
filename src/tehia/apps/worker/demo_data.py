"""Dados de exemplo da demonstração: função pura, sem I/O.

Os IDs das tarefas são determinísticos (pessoa + posição) e os dias fechados levam
uma marca no ``fechado_em``; é assim que ``limpar`` reconhece o que ``preparar`` criou.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Final
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia, fechar_dia
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa

DEMO_GOAL: Final = 9
CHALLENGE_DAYS_SEEDED: Final = 7
# Marca dos dias fechados pela demonstração (um fechamento real quase nunca cai nela).
DEMO_MARK_MICROSECOND: Final = 424242

_NAMESPACE: Final = UUID("6f9d1c52-2f1e-4a8b-9d0e-7a3b5c1e9f40")

_TODAY: Final[tuple[tuple[str, PesoTarefa], ...]] = (
    ("Enviar o relatório do mês", PesoTarefa.CRITICA),
    ("Pagar a conta de luz", PesoTarefa.MEDIA),
    ("Responder o e-mail do contador", PesoTarefa.MEDIA),
    ("Regar as plantas", PesoTarefa.LEVE),
)

# Tarefas feitas em cada um dos 7 dias, do mais antigo até ontem (o 4º fica abaixo da meta).
_HISTORY: Final[tuple[tuple[tuple[str, PesoTarefa], ...], ...]] = (
    (("Fechar o orçamento", PesoTarefa.CRITICA), ("Fazer compras", PesoTarefa.MEDIA),
     ("Lavar a louça", PesoTarefa.LEVE)),
    (("Entregar o projeto", PesoTarefa.CRITICA), ("Ligar para o banco", PesoTarefa.MEDIA),
     ("Separar o lixo", PesoTarefa.LEVE)),
    (("Preparar a reunião", PesoTarefa.CRITICA), ("Revisar o contrato", PesoTarefa.CRITICA),
     ("Arrumar a mesa", PesoTarefa.LEVE)),
    (("Organizar os boletos", PesoTarefa.CRITICA),),
    (("Estudar para a prova", PesoTarefa.CRITICA), ("Levar o carro à oficina", PesoTarefa.MEDIA),
     ("Guardar a roupa", PesoTarefa.LEVE)),
    (("Enviar a proposta", PesoTarefa.CRITICA), ("Declarar as despesas", PesoTarefa.CRITICA)),
    (("Publicar o portfólio", PesoTarefa.CRITICA), ("Marcar a vistoria", PesoTarefa.MEDIA),
     ("Limpar a caixa de entrada", PesoTarefa.MEDIA), ("Molhar a horta", PesoTarefa.LEVE)),
)  # fmt: skip

_MAX_DONE_PER_DAY: Final = max(len(day) for day in _HISTORY)


@dataclass(frozen=True, slots=True)
class SeedTask:
    id: UUID
    text: str
    weight: PesoTarefa
    created_at: datetime
    done_on: date | None = None
    """Dia local da conclusão; ``None`` é pendência de hoje."""


@dataclass(frozen=True, slots=True)
class DemoPlan:
    tasks: tuple[SeedTask, ...]
    days: tuple[Dia, ...]
    sequence: EstadoSequencia
    today: date


# Colegas fictícios da guilda: nunca ativos, sem consentimento e sem horário, para
# nenhum job do worker escolhê-los; o "telefone" não tem dígito, então não é número.
FICTIONAL_CHANNEL: Final = "demo"
FICTIONAL_STATUS: Final = "pausado"
DEMO_GUILD_NAME: Final = "Guilda de Exemplo"
OWNER_NICKNAME: Final = "Visitante"
_PHONE_PREFIX: Final = "demo-ficticio:"
_NO_DIGITS: Final = str.maketrans("0123456789", "ghijklmnop")

# Pontos por dia de cada colega, do mais antigo até hoje (vazio é dia sem tarefa).
_MEMBERS: Final[tuple[tuple[str, tuple[tuple[int, ...], ...]], ...]] = (
    ("Girassol", ((5, 5), (5, 5, 1), (5, 3, 3), (5, 5), (3, 3, 5), (5, 5), (5, 3))),
    ("Cometa", ((5, 5), (3, 1), (5, 5, 3), (), (5, 5), (5, 3), (5, 5))),
    ("Farol", ((3, 3), (5, 5), (1, 1), (5, 3), (5, 5), (), (3,))),
    ("Jangada", ((1,), (), (5, 3), (3, 3), (5, 5), (1, 3), ())),
)


@dataclass(frozen=True, slots=True)
class SeedPoint:
    task_id: UUID
    day: date
    points: int


@dataclass(frozen=True, slots=True)
class FictionalMember:
    id: UUID
    nickname: str
    phone: str
    points: tuple[SeedPoint, ...]


@dataclass(frozen=True, slots=True)
class GuildPlan:
    guild_id: UUID
    owner_nickname: str
    members: tuple[FictionalMember, ...]
    created_at: datetime
    """Com a marca da demonstração: é como ``limpar`` reconhece o apelido que criou."""


def demo_guild_id(user_id: UsuarioId) -> UUID:
    return uuid5(_NAMESPACE, f"{user_id}:guild")


def fictional_ids(user_id: UsuarioId) -> tuple[UUID, ...]:
    return tuple(uuid5(_NAMESPACE, f"{user_id}:member:{i}") for i in range(len(_MEMBERS)))


def build_guild_plan(user_id: UsuarioId, zone_name: str, now: datetime) -> GuildPlan:
    """Os 7 dias do ranking terminam hoje."""
    today = now.astimezone(ZoneInfo(zone_name)).date()
    first = today - timedelta(days=CHALLENGE_DAYS_SEEDED - 1)
    # Apelido é único no banco todo: o sufixo separa demonstrações de pessoas diferentes.
    suffix = demo_guild_id(user_id).hex[:4]
    members: list[FictionalMember] = []
    for member_id, (name, week) in zip(fictional_ids(user_id), _MEMBERS, strict=True):
        points = tuple(
            SeedPoint(
                uuid5(_NAMESPACE, f"{member_id}:{offset}:{i}"),
                first + timedelta(days=offset),
                value,
            )
            for offset, values in enumerate(week)
            for i, value in enumerate(values)
        )
        phone = _PHONE_PREFIX + member_id.hex.translate(_NO_DIGITS)
        members.append(FictionalMember(member_id, f"{name}_{suffix}", phone, points))
    return GuildPlan(
        demo_guild_id(user_id),
        f"{OWNER_NICKNAME}_{suffix}",
        tuple(members),
        now.replace(microsecond=DEMO_MARK_MICROSECOND),
    )


def today_task_ids(user_id: UsuarioId) -> tuple[UUID, ...]:
    return tuple(uuid5(_NAMESPACE, f"{user_id}:today:{i}") for i in range(len(_TODAY)))


def demo_task_ids(user_id: UsuarioId) -> tuple[UUID, ...]:
    """Todos os IDs que ``preparar`` pode ter criado, em qualquer data."""
    past = (
        uuid5(_NAMESPACE, f"{user_id}:past:{day}:{i}")
        for day in range(CHALLENGE_DAYS_SEEDED)
        for i in range(_MAX_DONE_PER_DAY)
    )
    return (*today_task_ids(user_id), *past)


def challenge_start(today: date) -> date:
    """Ontem é o dia 7: é o dia do card e do resumo."""
    return today - timedelta(days=CHALLENGE_DAYS_SEEDED)


def build_plan(user_id: UsuarioId, zone_name: str, now: datetime) -> DemoPlan:
    zone = ZoneInfo(zone_name)
    today = now.astimezone(zone).date()
    start = challenge_start(today)
    tasks: list[SeedTask] = []
    days: list[Dia] = []
    sequence = EstadoSequencia()
    for offset, done in enumerate(_HISTORY):
        day = start + timedelta(days=offset)
        noon = datetime.combine(day, time(12), tzinfo=zone)
        for i, (text, weight) in enumerate(done):
            task_id = uuid5(_NAMESPACE, f"{user_id}:past:{offset}:{i}")
            tasks.append(SeedTask(task_id, text, weight, noon + timedelta(seconds=i), day))
        points = sum(int(weight) for _, weight in done)
        closing = fechar_dia(sequence, day, points >= DEMO_GOAL)
        sequence = closing.estado
        closed_at = datetime.combine(day, time(23, 55, 0, DEMO_MARK_MICROSECOND), tzinfo=zone)
        days.append(
            Dia(
                usuario_id=user_id,
                dia=day,
                meta=DEMO_GOAL,
                pontos=points,
                situacao=closing.situacao,
                fechado_em=closed_at,
            )
        )
    for i, (task_id, (text, weight)) in enumerate(
        zip(today_task_ids(user_id), _TODAY, strict=True)
    ):
        tasks.append(SeedTask(task_id, text, weight, now + timedelta(microseconds=i)))
    return DemoPlan(tuple(tasks), tuple(days), sequence, today)
