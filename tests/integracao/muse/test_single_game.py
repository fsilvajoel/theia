"""Um jogo só contra Postgres real: dias ativos vistos na mesma transação da conclusão."""

from collections.abc import AsyncIterator

import pytest

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.muse.gamification import SqlGamification
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.settings import Settings
from tests.fakes.fake_configuracao import FakeConfiguracao

from .test_completion import URL, Cenario

pytestmark = pytest.mark.integracao


@pytest.fixture
async def scenario() -> AsyncIterator[Cenario]:
    engine = criar_engine(
        Settings(DATABASE_URL=URL, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    built = Cenario(engine)
    yield built
    await built.limpar()
    await engine.dispose()


async def test_muse_tools_speak_active_days_and_keep_recording_points(scenario: Cenario) -> None:
    person = await scenario.pessoa()
    task = await scenario.tarefa(person, "regar as plantas")
    tools = SqlGamification(
        scenario.engine,
        scenario.relogio,
        FakeConfiguracao({"jogo_unico_ativo": "true"}),
        Textos.carregar(),
    )

    before = await tools.show_progress(person)
    upcoming = await tools.next_action(person)
    first = await tools.record_completion(person, task)
    repeated = await tools.record_completion(person, task)
    after = await tools.show_progress(person)

    assert (before.points_today, before.daily_goal, before.active_days) == (0, None, 0)
    assert upcoming.task is not None
    assert upcoming.task.points is None
    assert (first.points_today, first.daily_goal) == (3, None)
    assert (first.active_days, first.current_streak) == (1, 1)
    assert repeated.active_days == 1
    assert repeated.message != first.message
    assert (after.active_days, after.current_streak, after.longest_streak) == (1, 1, None)
    assert after.completed_today == 1
    assert (repeated.points_today, after.points_today) == (3, 3)
    assert "ponto" not in before.message.lower()
    for output in (first, repeated, after):
        assert output.message.endswith("Pontos de hoje: 3.")
    assert await scenario.coluna(
        "SELECT pontos FROM pontos_eventos WHERE usuario_id = :u", u=person.user_id
    ) == [3]
