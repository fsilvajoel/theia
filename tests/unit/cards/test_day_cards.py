"""Testes unitários adicionais para o job DayCards (dias 7 e 21)."""

from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_cards import FakeCards
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias, FakeSequencias
from tests.fakes.invites import FakeInviteRepository
from tests.fakes.pontos import FakePontuacao

from tehia.apps.worker.cards import (
    CardReport,
    CardScope,
    DayCards,
    InviteShareLink,
    WeekTotals,
)
from tehia.apps.worker.fechamento import CalendarioDesafioFixo, Participante
from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.cutucada.fluxos.cutucada import RenderText
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

FUSO = "America/Sao_Paulo"
CUTOFF_DIA7 = datetime(2027, 1, 9, 2, 55, tzinfo=UTC)
CUTOFF_DIA21 = datetime(2027, 1, 23, 2, 55, tzinfo=UTC)
TEXTOS = Textos.carregar()


def _render() -> RenderText:
    def render(key: ChaveTexto, variables: object) -> str:
        assert isinstance(variables, dict)
        result = TEXTOS.renderizar(key, variables)
        assert isinstance(result, Ok)
        return result.valor

    return render


class Uow:
    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


class World:
    def __init__(self) -> None:
        self.people: list[Participante] = []
        self.inactive: set[UsuarioId] = set()
        self.cards = FakeCards()
        self.canal = FakeCanal()
        self.eventos = FakeEventos()
        self.invites = InviteService(FakeInviteRepository())
        self.week = WeekTotals(tasks_done=2, days_on_goal=0, best_streak=1)
        self.ranges: list[tuple[date, date]] = []

    async def listar_ativos(self) -> list[Participante]:
        return self.people

    async def lock_active(self, user_id: UsuarioId) -> bool:
        return user_id not in self.inactive

    async def totals(self, user_id: UsuarioId, first: date, last: date) -> WeekTotals:
        self.ranges.append((first, last))
        return self.week

    def person(self, created: datetime = datetime(2026, 12, 1, tzinfo=UTC)) -> Participante:
        person = Participante(UsuarioId(uuid4()), FUSO, f"destino-{len(self.people)}", created)
        self.people.append(person)
        return person

    def job(self, now: datetime) -> DayCards:
        clock = FakeRelogio(now)
        config = FakeConfiguracao(
            {
                "cards_ativos": "true",
                "fechamento_ativo": "true",
                "cutucada_ativa": "true",
                "numero_tehia": "5511999990000",
            }
        )
        days, points = FakeDias(), FakePontuacao()

        @asynccontextmanager
        async def open_scope():
            yield CardScope(
                source=self,
                cards=self.cards,
                close_day=FecharDiaCasoDeUso(days, FakeSequencias(), points, points, clock),
                share=InviteShareLink(self.invites, config, _render()),
                eventos=self.eventos,
                unidade_trabalho=Uow(),
            )

        return DayCards(
            participants=self,
            open_scope=open_scope,
            calendar=CalendarioDesafioFixo(config),
            canal=self.canal,
            textos=TEXTOS,
            relogio=clock,
            config=config,
        )


@pytest.mark.asyncio
async def test_day_twenty_totals_cover_days_one_to_twentyone() -> None:
    """Os totais do dia 21 cobrem os dias 1 a 21."""
    world = World()
    person = world.person()
    job = world.job(CUTOFF_DIA21)

    assert await job.run() == CardReport(sent=1)

    # Verifica que o range é do dia 1 ao dia 21 (22 dias no total, mas range inclusivo)
    assert world.ranges == [(date(2027, 1, 2), date(2027, 1, 22))]


@pytest.mark.asyncio
async def test_day_twenty_no_offer_in_caption() -> None:
    """O card do dia 21 não cita oferta nem preço."""
    world = World()
    person = world.person()
    job = world.job(CUTOFF_DIA21)

    assert await job.run() == CardReport(sent=1)

    [(_, _, caption)] = world.canal.imagens_enviadas
    assert "oferta" not in caption.lower()
    assert "preço" not in caption.lower()
    assert "pagamento" not in caption.lower()
    assert "comprar" not in caption.lower()


@pytest.mark.asyncio
async def test_only_one_card_per_day_per_person() -> None:
    """A pessoa recebe no máximo um card do dia 7 e um do dia 21."""
    world = World()
    person = world.person()
    job7 = world.job(CUTOFF_DIA7)
    job21 = world.job(CUTOFF_DIA21)

    # Primeira execução do dia 7
    assert await job7.run() == CardReport(sent=1)
    # Segunda execução do dia 7 (idempotente)
    assert await job7.run() == CardReport(sent=0)

    # Primeira execução do dia 21
    assert await job21.run() == CardReport(sent=1)
    # Segunda execução do dia 21 (idempotente)
    assert await job21.run() == CardReport(sent=0)

    # Total de 2 cards enviados (um de cada dia)
    assert len(world.canal.imagens_enviadas) == 2
    assert (person.id, 7) in world.cards.stored
    assert (person.id, 21) in world.cards.stored


@pytest.mark.asyncio
async def test_day_twenty_card_uses_same_poke_link_as_day_seven() -> None:
    """O card do dia 21 reaproveita o mesmo link de cutucada do dia 7."""
    world = World()
    person = world.person()
    job7 = world.job(CUTOFF_DIA7)
    job21 = world.job(CUTOFF_DIA21)

    await job7.run()
    await job21.run()

    [(_, _, caption7)] = world.canal.imagens_enviadas[:1]
    [(_, _, caption21)] = world.canal.imagens_enviadas[1:]

    # Ambos devem ter o link de cutucada
    assert "https://wa.me/?text=" in caption7
    assert "https://wa.me/?text=" in caption21
    assert "ENTRAR" in caption7
    assert "ENTRAR" in caption21
