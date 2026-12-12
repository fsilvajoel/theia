"""MC-19: limpeza horária do estado expirado, com evento ``estado.expirado`` e só a contagem."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_relogio import FakeRelogio

from tehia.apps.worker.tarefas import (
    NOME_TAREFA_LIMPEZA,
    limpar_estados_expirados,
    registrar_limpeza_estados,
)
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.conversa.estado import TTL_ESTADO
from tehia.shared.ids import UsuarioId

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
INICIO_DA_HORA = AGORA.timestamp()


def _usuario() -> UsuarioId:
    return UsuarioId(uuid4())


async def _semear(repo: FakeRepositorioEstado, quando: datetime) -> UsuarioId:
    usuario = _usuario()
    await repo.salvar(usuario, "nota", "passo", {}, quando)
    return usuario


async def test_remove_so_expirados_e_registra_a_contagem() -> None:
    repo = FakeRepositorioEstado()
    eventos = FakeEventos()
    await _semear(repo, AGORA - TTL_ESTADO - timedelta(hours=1))
    await _semear(repo, AGORA - TTL_ESTADO - timedelta(minutes=5))
    vivo = await _semear(repo, AGORA - timedelta(hours=1))

    removidos = await limpar_estados_expirados(repo, eventos, FakeRelogio(AGORA))

    assert removidos == 2
    assert await repo.obter(vivo, AGORA) is not None
    assert len(eventos.registrados) == 1
    evento = eventos.registrados[0]
    assert evento.tipo == TipoEvento("estado.expirado")
    assert evento.usuario_id is None
    assert evento.ocorrido_em == AGORA
    assert dict(evento.dados) == {"quantidade": 2}


async def test_sem_expirados_registra_contagem_zero() -> None:
    repo = FakeRepositorioEstado()
    eventos = FakeEventos()

    removidos = await limpar_estados_expirados(repo, eventos, FakeRelogio(AGORA))

    assert removidos == 0
    assert [dict(e.dados) for e in eventos.registrados] == [{"quantidade": 0}]


def _app() -> tuple[App, FakeRepositorioEstado, FakeEventos]:
    app = App(connector=InMemoryConnector())
    repo = FakeRepositorioEstado()
    eventos = FakeEventos()
    registrar_limpeza_estados(app, repo, eventos, FakeRelogio(AGORA))
    return app, repo, eventos


def test_tarefa_periodica_roda_de_hora_em_hora() -> None:
    app, _, _ = _app()

    periodicas = list(app.periodic_registry.periodic_tasks.values())

    assert [p.task.name for p in periodicas] == [NOME_TAREFA_LIMPEZA]
    assert periodicas[0].cron == "0 * * * *"


async def test_tarefa_executada_pelo_worker_limpa_e_registra(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Pior caso do relógio real: 1 min depois da hora cheia, o deferrer periódico
    # do worker enfileiraria uma segunda limpeza (dentro do max_delay).
    monkeypatch.setattr("procrastinate.periodic.time.time", lambda: INICIO_DA_HORA + 60)
    app, repo, eventos = _app()
    # O agendamento é coberto por test_tarefa_periodica_roda_de_hora_em_hora; aqui
    # o worker roda só o job enfileirado, sem o deferrer periódico.
    app.periodic_registry.periodic_tasks.clear()
    await _semear(repo, AGORA - TTL_ESTADO - timedelta(hours=2))
    async with app.open_async():
        await app.tasks[NOME_TAREFA_LIMPEZA].defer_async(timestamp=0)
        await app.run_worker_async(wait=False)

    assert [dict(e.dados) for e in eventos.registrados] == [{"quantidade": 1}]
