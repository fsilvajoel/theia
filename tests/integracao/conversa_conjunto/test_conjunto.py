"""Nota do bot no conjunto de conversas inventadas (integração, sem IA real).

Falha se um caso de fase já entregue quebrar ou se qualquer caso concluir a
tarefa errada. ``-s`` mostra a nota e as idas ao banco por mensagem.
"""

import os
from collections import Counter
from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.settings import Settings
from tests.integracao.conversa_conjunto.cases import CASES
from tests.integracao.conversa_conjunto.harness import Outcome, RoundTrips, run_case

pytestmark = pytest.mark.integracao

DELIVERED_PHASE = 3


def database_url() -> str:
    return os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )


@pytest.fixture
async def database() -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], RoundTrips]]:
    engine = criar_engine(
        Settings(
            DATABASE_URL=database_url(),
            EVOLUTION_API_KEY="x",
            WEBHOOK_APIKEY="x",
            CHAVE_MESTRA="x",
        )
    )
    trips = RoundTrips()
    trips.attach(engine)
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False), trips
    await engine.dispose()


def _report(outcomes: list[Outcome]) -> str:
    total = Counter(o.case.group for o in outcomes)
    passed = Counter(o.case.group for o in outcomes if not o.failures)
    trips = sorted(n for o in outcomes for n in o.round_trips)
    lines = [f"nota: {sum(passed.values())}/{len(outcomes)}"]
    lines += [f"  {group}: {passed[group]}/{total[group]}" for group in total]
    lines.append(f"tarefa errada concluída: {sum(o.wrong_completion for o in outcomes)}")
    lines.append(
        f"idas ao banco por mensagem: média {sum(trips) / len(trips):.1f}, "
        f"mediana {trips[len(trips) // 2]}, máximo {trips[-1]}"
    )
    lines += [f"- {o.case.name}: {'; '.join(o.failures)}" for o in outcomes if o.failures]
    return "\n".join(lines)


async def test_conversation_set(
    database: tuple[async_sessionmaker[AsyncSession], RoundTrips],
) -> None:
    sessions, trips = database
    outcomes = [await run_case(case, sessions, trips, smart=case.phase == 3) for case in CASES]
    print(_report(outcomes))  # noqa: T201
    broken = [o.case.name for o in outcomes if o.failures and o.case.phase <= DELIVERED_PHASE]
    wrong = [o.case.name for o in outcomes if o.wrong_completion]
    assert not broken, _report(outcomes)
    assert not wrong, f"concluiu a tarefa errada: {wrong}"


async def test_interpreter_on_does_not_change_what_code_already_understands(
    database: tuple[async_sessionmaker[AsyncSession], RoundTrips],
) -> None:
    """Com a flag ligada e a IA sem nada a dizer, o conjunto se comporta igual."""
    sessions, trips = database
    outcomes = [
        await run_case(case, sessions, trips, smart=True) for case in CASES if case.phase < 3
    ]
    broken = [o for o in outcomes if o.failures]
    assert not broken, _report(outcomes)
