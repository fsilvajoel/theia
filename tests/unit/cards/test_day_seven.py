"""Envio dos cards dos dias 7 e 21: agendamento, falhas, reenvio e texto."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from urllib.parse import unquote
from uuid import uuid4

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_cards import FakeCards
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias, FakeSequencias
from tests.fakes.invites import FakeInviteRepository
from tests.fakes.pontos import FakePontuacao

from tehia.apps.worker.cards import (
    CRON_CARDS,
    NOME_TAREFA_CARDS,
    CardReport,
    CardScope,
    DayCards,
    InviteShareLink,
    WeekTotals,
    register_cards,
)
from tehia.apps.worker.fechamento import CalendarioDesafioFixo, Participante
from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.fluxos.card import FluxoCard
from tehia.modulos.cards.infra.renderer import render_card
from tehia.modulos.conversa.app.etapa_comando import COMANDOS_PADRAO, EtapaComando
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.cutucada.fluxos.cutucada import RenderText
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso
from tehia.shared.conversa.acoes import ChaveTexto, EnviarImagem, EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, MensagemRecebida, ReciboEnvio
from tehia.shared.resultado import Err, Ok, Resultado

FUSO = "America/Sao_Paulo"
# Dia 7 do desafio: 08/01/2027; 23h55 em São Paulo (UTC-3).
CUTOFF_DIA7 = datetime(2027, 1, 9, 2, 55, tzinfo=UTC)
# Dia 21 do desafio: 22/01/2027; 23h55 em São Paulo (UTC-3).
CUTOFF_DIA21 = datetime(2027, 1, 23, 2, 55, tzinfo=UTC)
TEXTOS = Textos.carregar()


def _render() -> RenderText:
    def render(key: ChaveTexto, variables: object) -> str:
        assert isinstance(variables, dict)
        result = TEXTOS.renderizar(key, variables)
        assert isinstance(result, Ok)
        return result.valor

    return render


class FailingCanal(FakeCanal):
    refusals: int = 1

    async def enviar_imagem(
        self, destino: str, imagem: bytes, legenda: str
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        if self.refusals:
            self.refusals -= 1
            return Err(ErroCanal("canal.falha_envio", "indisponível"))
        return await super().enviar_imagem(destino, imagem, legenda)


class Uow:
    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


@dataclass
class World:
    people: list[Participante] = field(default_factory=list)
    inactive: set[UsuarioId] = field(default_factory=set)
    cards: FakeCards = field(default_factory=FakeCards)
    canal: FakeCanal = field(default_factory=FakeCanal)
    eventos: FakeEventos = field(default_factory=FakeEventos)
    invites: InviteService = field(default_factory=lambda: InviteService(FakeInviteRepository()))
    week: WeekTotals = WeekTotals(tasks_done=2, days_on_goal=0, best_streak=1)
    ranges: list[tuple[date, date]] = field(default_factory=list)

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

    def job(self, now: datetime, values: dict[str, str] | None = None) -> DayCards:
        clock = FakeRelogio(now)
        config = FakeConfiguracao(
            {
                "cards_ativos": "true",
                "fechamento_ativo": "true",
                "cutucada_ativa": "true",
                "numero_tehia": "5511999990000",
            }
            if values is None
            else values
        )
        days, points = FakeDias(), FakePontuacao()

        @asynccontextmanager
        async def open_scope() -> AsyncIterator[CardScope]:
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
async def test_sends_day_seven_card_with_invite_link_and_stores_numbers() -> None:
    world = World()
    person = world.person()
    job = world.job(CUTOFF_DIA7)

    assert await job.run() == CardReport(sent=1)
    assert await job.run() == CardReport()

    [(destination, image, caption)] = world.canal.imagens_enviadas
    assert destination == person.destino
    assert image.startswith(b"\x89PNG")
    assert "https://wa.me/?text=" in caption
    assert "ENTRAR" in unquote(unquote(caption))
    assert world.cards.stored[(person.id, 7)] == CardNumbers(7, 2, 0, 1)
    assert world.ranges == [(date(2027, 1, 2), date(2027, 1, 8))]


@pytest.mark.asyncio
async def test_sends_day_twentyone_card_without_offer_and_stores_numbers() -> None:
    world = World()
    person = world.person()
    job = world.job(CUTOFF_DIA21)

    assert await job.run() == CardReport(sent=1)
    assert await job.run() == CardReport()

    [(destination, image, caption)] = world.canal.imagens_enviadas
    assert destination == person.destino
    assert image.startswith(b"\x89PNG")
    assert "https://wa.me/?text=" in caption
    assert "ENTRAR" in unquote(unquote(caption))
    # Dia 21: legenda não cita oferta nem preço
    assert "oferta" not in caption.lower()
    assert "preço" not in caption.lower()
    assert "pagamento" not in caption.lower()
    assert world.cards.stored[(person.id, 21)] == CardNumbers(21, 2, 0, 1)
    assert world.ranges == [(date(2027, 1, 2), date(2027, 1, 22))]


@pytest.mark.asyncio
async def test_card_dia_21_sem_link() -> None:
    """Sem número da Tehia configurado, o card do dia 21 sai com legenda sem link."""
    world = World()
    person = world.person()
    job = world.job(
        CUTOFF_DIA21,
        {
            "cards_ativos": "true",
            "fechamento_ativo": "true",
            "cutucada_ativa": "true",
        },
    )

    assert await job.run() == CardReport(sent=1)

    [(destination, image, caption)] = world.canal.imagens_enviadas
    assert destination == person.destino
    assert image.startswith(b"\x89PNG")
    assert caption == (
        "Aqui está o card dos seus 21 dias de desafio.\n\n"
        "Para ver de novo, mande CARD."
    )
    assert world.cards.stored[(person.id, 21)] == CardNumbers(21, 2, 0, 1)


@pytest.mark.parametrize(
    "now",
    [
        CUTOFF_DIA7 - timedelta(minutes=1),
        CUTOFF_DIA7 + timedelta(hours=2, minutes=1),
        CUTOFF_DIA7 - timedelta(days=1),
        CUTOFF_DIA7 + timedelta(days=1),
        CUTOFF_DIA21 - timedelta(minutes=1),
        CUTOFF_DIA21 + timedelta(hours=2, minutes=1),
        CUTOFF_DIA21 - timedelta(days=1),
        CUTOFF_DIA21 + timedelta(days=1),
    ],
)
@pytest.mark.asyncio
async def test_nothing_outside_card_windows(now: datetime) -> None:
    world = World()
    world.person()

    assert await world.job(now).run() == CardReport()
    assert world.canal.imagens_enviadas == []
    assert world.cards.stored == {}


@pytest.mark.parametrize(
    "values",
    [{}, {"fechamento_ativo": "true"}, {"cards_ativos": "true"}],
)
@pytest.mark.asyncio
async def test_flags_off_send_nothing(values: dict[str, str]) -> None:
    world = World()
    world.person()

    assert await world.job(CUTOFF_DIA7, values).run() == CardReport()
    assert await world.job(CUTOFF_DIA21, values).run() == CardReport()
    assert world.canal.imagens_enviadas == []


@pytest.mark.asyncio
async def test_paused_and_late_signup_get_nothing() -> None:
    world = World()
    world.inactive.add(world.person().id)
    # Pessoa que entra depois do dia 7 mas antes do dia 21
    late_person = world.person(created=CUTOFF_DIA7 + timedelta(hours=1))

    # Dia 7: não recebe (entrou tarde)
    assert await world.job(CUTOFF_DIA7 + timedelta(hours=1)).run() == CardReport()
    # Dia 21: recebe (entrou antes do dia 21)
    assert await world.job(CUTOFF_DIA21 + timedelta(hours=1)).run() == CardReport(sent=1)
    assert len(world.canal.imagens_enviadas) == 1
    assert (late_person.id, 21) in world.cards.stored
    assert (late_person.id, 7) not in world.cards.stored


@pytest.mark.asyncio
async def test_refused_send_is_retried_without_duplicate() -> None:
    world = World(canal=FailingCanal())
    world.person()
    job = world.job(CUTOFF_DIA7)

    assert await job.run() == CardReport(failures=1)
    assert await job.run() == CardReport(sent=1)
    assert await job.run() == CardReport()
    assert len(world.canal.imagens_enviadas) == 1


@pytest.mark.asyncio
async def test_idempotent_resend_day_seven_and_day_twentyone() -> None:
    world = World()
    person = world.person()
    job7 = world.job(CUTOFF_DIA7)
    job21 = world.job(CUTOFF_DIA21)

    assert await job7.run() == CardReport(sent=1)
    assert await job7.run() == CardReport()  # idempotente
    assert await job21.run() == CardReport(sent=1)
    assert await job21.run() == CardReport()  # idempotente
    assert len(world.canal.imagens_enviadas) == 2
    assert (person.id, 7) in world.cards.stored
    assert (person.id, 21) in world.cards.stored


def test_periodic_task_is_registered() -> None:
    app = App(connector=InMemoryConnector())
    register_cards(app, World().job(CUTOFF_DIA7))

    assert NOME_TAREFA_CARDS in app.tasks
    assert [task.cron for task in app.periodic_registry.periodic_tasks.values()] == [CRON_CARDS]


def _context(user_id: UsuarioId) -> Contexto:
    user = UsuarioContexto(id=user_id, status="ativo", fuso=FUSO, destino="destino")
    return Contexto(usuario=user, agora=CUTOFF_DIA7, id_entrada="e1", flags={})


def _message(text: str) -> MensagemRecebida:
    return MensagemRecebida("evolution", "m1", "destino", "texto", text, False, "")


def _flow(cards: FakeCards, number: str | None = None) -> FluxoCard:
    config = FakeConfiguracao({} if number is None else {"numero_tehia": number})
    invites = InviteService(FakeInviteRepository())
    return FluxoCard(cards, InviteShareLink(invites, config, _render()))


@pytest.mark.asyncio
async def test_resend_regenerates_from_stored_numbers_day_seven() -> None:
    user_id = UsuarioId(uuid4())
    numbers = CardNumbers(7, 12, 4, 3)
    cards = FakeCards(stored={(user_id, 7): numbers})

    result = await _flow(cards).iniciar(_message("card"), _context(user_id))

    assert result == Ok(
        [EnviarImagem(render_card(numbers), ChaveTexto("cards.legenda_sem_link"), {})]
    )


@pytest.mark.asyncio
async def test_resend_regenerates_from_stored_numbers_day_twentyone() -> None:
    user_id = UsuarioId(uuid4())
    numbers = CardNumbers(21, 50, 15, 7)
    cards = FakeCards(stored={(user_id, 21): numbers})

    result = await _flow(cards).iniciar(_message("card"), _context(user_id))

    assert result == Ok(
        [EnviarImagem(render_card(numbers), ChaveTexto("cards.legenda_dia21_sem_link"), {})]
    )


@pytest.mark.asyncio
async def test_resend_without_stored_card_explains() -> None:
    result = await _flow(FakeCards()).iniciar(_message("card"), _context(UsuarioId(uuid4())))

    assert result == Ok([EnviarTexto(ChaveTexto("cards.indisponivel"))])


@pytest.mark.asyncio
async def test_resend_picks_latest_card_when_both_days_stored() -> None:
    user_id = UsuarioId(uuid4())
    numbers7 = CardNumbers(7, 12, 4, 3)
    numbers21 = CardNumbers(21, 50, 15, 7)
    cards = FakeCards(stored={(user_id, 7): numbers7, (user_id, 21): numbers21})

    result = await _flow(cards).iniciar(_message("card"), _context(user_id))

    # Deve enviar o card mais recente (dia 21)
    assert result == Ok(
        [EnviarImagem(render_card(numbers21), ChaveTexto("cards.legenda_dia21_sem_link"), {})]
    )


@pytest.mark.parametrize(("flag", "handled"), [("true", True), ("false", False)])
@pytest.mark.asyncio
async def test_card_command_follows_flag(flag: str, handled: bool) -> None:
    registry = RegistroFluxos([_flow(FakeCards())], comandos=COMANDOS_PADRAO)
    stage = EtapaComando(registry, FakeConfiguracao({"cards_ativos": flag}))

    decision = await stage.aplicar(_message("Meu card!"), None, _context(UsuarioId(uuid4())))

    assert (decision is not None) is handled
