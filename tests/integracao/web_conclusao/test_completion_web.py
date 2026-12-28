"""Conclusão comum chamada pela web e descarte de tarefa pendente, em Postgres real."""

import os
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.conclusao import CompletionStatus, complete_task
from tehia.modulos.captura.tarefa.dominio.tarefa import TarefaId
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.settings import Settings
from tehia.shared.portas.lembretes import reminder_question_id
from tests.integracao.muse.test_completion import FUSO, Cenario

pytestmark = pytest.mark.integracao

URL = os.environ.get(
    "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5460/tehia"
)


@pytest.fixture
async def scenario() -> AsyncIterator[Cenario]:
    engine = criar_engine(
        Settings(DATABASE_URL=URL, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    scenario = Cenario(engine)
    yield scenario
    await scenario.limpar()
    await engine.dispose()


async def _is_open(scenario: Cenario, task_id: UUID, touch: int) -> bool:
    (answered_at,) = await scenario.coluna(
        "SELECT respondida_em FROM perguntas WHERE id = :q",
        q=reminder_question_id(task_id, touch),
    )
    return answered_at is None


async def test_completion_closes_the_three_reminder_questions_of_that_task(
    scenario: Cenario,
) -> None:
    person = await scenario.pessoa()
    older = await scenario.tarefa(person, "lembrada antes")
    latest = await scenario.tarefa(person, "lembrada por último")
    await scenario.lembrar(person, older)
    await scenario.lembrar(person, latest)
    # Perguntas do 2º e 3º toques, iguais à do 1º.
    async with AsyncSession(scenario.engine) as session, session.begin():
        for touch in (2, 3):
            await session.execute(
                text(
                    "INSERT INTO perguntas "
                    "(id, usuario_id, fluxo, opcoes, criada_em, expira_em) "
                    "SELECT :new, usuario_id, fluxo, opcoes, criada_em, expira_em "
                    "FROM perguntas WHERE id = :first"
                ),
                {
                    "new": reminder_question_id(older, touch),
                    "first": reminder_question_id(older, 1),
                },
            )

    result = await complete_task(
        scenario.engine, scenario.relogio, person.user_id, FUSO, older, source="web"
    )

    assert result.status is CompletionStatus.COMPLETED
    assert [await _is_open(scenario, older, touch) for touch in (1, 2, 3)] == [False] * 3
    assert await _is_open(scenario, latest, 1)


async def test_discard_pending_only_takes_own_pending_tasks(scenario: Cenario) -> None:
    person = await scenario.pessoa()
    other = await scenario.pessoa()
    pending = TarefaId(await scenario.tarefa(person, "pendente"))
    done = TarefaId(await scenario.tarefa(person, "feita"))
    someone_elses = TarefaId(await scenario.tarefa(other, "de outra pessoa"))
    await complete_task(scenario.engine, scenario.relogio, person.user_id, FUSO, done, source="web")

    async with AsyncSession(scenario.engine) as session, session.begin():
        tasks = RepositorioTarefasSQL(session)
        outcomes = [
            await tasks.discard_pending(person.user_id, task_id)
            for task_id in (pending, pending, done, someone_elses)
        ]

    assert outcomes == [True, False, False, False]
    assert await scenario.status(pending) == "descartada"
    assert await scenario.status(done) == "feita"
    assert await scenario.status(someone_elses) == "pendente"
