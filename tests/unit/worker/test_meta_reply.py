"""Respostas à pergunta de meta passando pelo roteador de produção, com fakes."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.fechamento import FakeDias
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.portas_worker import AGORA, portas_fake

from tehia.apps.worker.checkin import PerguntaMetaSQL
from tehia.apps.worker.composicao import montar_processador
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.meta import META_PADRAO
from tehia.shared.conversa.acoes import ChaveTexto, Perguntar
from tehia.shared.conversa.contexto import UsuarioContexto
from tehia.shared.conversa.estado import ESPERA_NUMERO
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida

PHONE = "5511988887777"
TODAY = AGORA.date()
BEFORE = AGORA - timedelta(minutes=10)


class Scenario:
    def __init__(self) -> None:
        self.ports, self.channel, _, _ = portas_fake()
        assert isinstance(self.ports.identidade, FakeIdentidade)
        assert isinstance(self.ports.perguntas, FakePerguntas)
        assert isinstance(self.ports.dias, FakeDias)
        self.questions = self.ports.perguntas
        self.days = self.ports.dias
        self.user = UsuarioContexto(UsuarioId(uuid4()), "ativo", "America/Sao_Paulo", PHONE)
        self.ports.identidade._por_chave[("evolution", PHONE)] = self.user  # noqa: SLF001
        self.processor = montar_processador(self.ports)
        self.sent = 0

    async def checkin_meta(self, at: datetime = BEFORE) -> None:
        question = PerguntaMetaSQL(
            self.days, self.channel, self.ports.textos, self.ports.repositorio_estado
        )
        await question.perguntar(self.user.id, PHONE, self.user.fuso, at)

    async def open_question(self, flow: str, options: tuple[str, ...], at: datetime) -> PerguntaId:
        question_id = PerguntaId(uuid4())
        await self.questions.registrar(
            self.user.id,
            Perguntar(
                pergunta_id=question_id,
                fluxo=flow,
                chave=ChaveTexto("teste.pergunta"),
                opcoes=tuple(ChaveTexto(option) for option in options),
                expira_em=AGORA + timedelta(hours=10),
            ),
            options,
            at,
        )
        return question_id

    async def reminder(self, at: datetime) -> PerguntaId:
        return await self.open_question("lembrete", ("Fiz", "Adiar 15 min", "Hoje não"), at)

    async def battery(self, at: datetime) -> PerguntaId:
        return await self.open_question("bateria", ("Baixa", "Média", "Cheia", "Pular"), at)

    async def say(self, text: str) -> str:
        self.sent += 1
        message = MensagemRecebida(
            canal="evolution",
            id_externo=f"m{self.sent}",
            remetente=PHONE,
            tipo="texto",
            texto=text,
            encaminhada=False,
            recebida_em=AGORA.isoformat(),
        )
        await self.processor.executar(message)
        return self.channel.mensagens_enviadas[-1][1]

    def goal(self) -> int | None:
        day = self.days.dias.get((self.user.id, TODAY))
        return None if day is None else day.meta

    def confirmed(self, goal: int) -> str:
        return f"Combinado. Sua meta de hoje é {goal} pontos."


@pytest.mark.parametrize("text", ["sim", "Sim!", "s", "yes", "y"])
async def test_yes_to_checkin_question_saves_suggested_goal(text: str) -> None:
    scenario = Scenario()
    await scenario.checkin_meta()

    assert await scenario.say(text) == scenario.confirmed(META_PADRAO)
    assert scenario.goal() == META_PADRAO


async def test_yes_is_not_stolen_by_battery_question_sent_before() -> None:
    scenario = Scenario()
    await scenario.battery(BEFORE)
    await scenario.checkin_meta()

    assert await scenario.say("sim") == scenario.confirmed(META_PADRAO)


async def test_yes_after_newer_question_does_not_change_goal() -> None:
    scenario = Scenario()
    await scenario.checkin_meta()
    await scenario.reminder(AGORA)

    assert (await scenario.say("sim")).startswith("Tem uma pergunta aberta")
    assert scenario.goal() is None


@pytest.mark.parametrize("number", [3, 7])
async def test_number_to_checkin_question_saves_that_number(number: int) -> None:
    scenario = Scenario()
    await scenario.battery(BEFORE)
    await scenario.checkin_meta()

    assert await scenario.say(str(number)) == scenario.confirmed(number)
    assert scenario.goal() == number


async def test_one_to_checkin_question_asks_minimum_and_yes_saves_three() -> None:
    scenario = Scenario()
    await scenario.battery(BEFORE)
    await scenario.checkin_meta()

    assert (await scenario.say("1")).startswith("A meta mínima é 3")
    assert await scenario.say("sim") == scenario.confirmed(3)


async def test_no_to_checkin_question_asks_how_many() -> None:
    scenario = Scenario()
    await scenario.checkin_meta()

    assert (await scenario.say("não")).startswith("Quantos pontos")
    assert await scenario.say("5") == scenario.confirmed(5)


async def test_checkin_text_without_history_is_neutral() -> None:
    scenario = Scenario()
    await scenario.checkin_meta()

    assert "últimos dias" not in scenario.channel.mensagens_enviadas[-1][1]


async def test_checkin_text_with_history_mentions_it() -> None:
    scenario = Scenario()
    yesterday = TODAY - timedelta(days=1)
    scenario.days.dias[(scenario.user.id, yesterday)] = Dia(
        scenario.user.id, yesterday, 10, pontos=10, fechado_em=BEFORE
    )
    await scenario.checkin_meta()

    assert "últimos dias" in scenario.channel.mensagens_enviadas[-1][1]


async def test_digit_answers_reminder_sent_after_and_goal_stays_pending() -> None:
    scenario = Scenario()
    await scenario.checkin_meta()
    reminder = await scenario.reminder(AGORA)

    await scenario.say("1")

    assert scenario.questions.respostas == {reminder: 0}
    assert scenario.goal() is None
    state = await scenario.ports.repositorio_estado.obter(scenario.user.id, AGORA)
    assert state is not None
    assert state.fluxo == "meta"
    assert await scenario.say("8") == scenario.confirmed(8)


async def test_digit_skips_reminder_sent_before() -> None:
    scenario = Scenario()
    await scenario.reminder(BEFORE - timedelta(minutes=1))
    await scenario.checkin_meta()

    assert await scenario.say("3") == scenario.confirmed(3)
    assert scenario.questions.respostas == {}


@pytest.mark.parametrize(("sent_after", "answered"), [(True, True), (False, False)])
async def test_weight_flow_digit_follows_the_latest_question(
    sent_after: bool, answered: bool
) -> None:
    scenario = Scenario()
    await scenario.ports.repositorio_estado.salvar(
        scenario.user.id,
        "peso",
        "tarefa",
        {ESPERA_NUMERO: True, "expira_em": (AGORA + timedelta(hours=1)).isoformat(), "n": 0},
        BEFORE,
    )
    offset = timedelta(minutes=1)
    reminder = await scenario.reminder(BEFORE + offset if sent_after else BEFORE - offset)

    await scenario.say("1")

    assert (reminder in scenario.questions.respostas) is answered
