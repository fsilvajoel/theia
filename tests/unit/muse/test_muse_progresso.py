"""Progresso lido pelo conector: meta, sequências, fuso e nenhuma gravação."""

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias
from tests.fakes.pontos import FakePontuacao

from tehia.modulos.pontuacao.casos_de_uso.consultar_progresso import (
    ProgressSummary,
    ShowProgressUseCase,
)
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa

AGORA = datetime(2026, 12, 12, 15, 0, tzinfo=UTC)
HOJE = date(2026, 12, 12)
FUSO = "America/Sao_Paulo"
USUARIO = UsuarioId(uuid4())


class _Streaks:
    def __init__(self, states: dict[UUID, EstadoSequencia] | None = None) -> None:
        self.states = states or {}

    async def read(self, user_id: UUID) -> EstadoSequencia:
        return self.states.get(user_id, EstadoSequencia())


async def _show(
    points: FakePontuacao, days: FakeDias, streaks: _Streaks, now: datetime = AGORA
) -> ProgressSummary:
    use_case = ShowProgressUseCase(points, days, streaks, FakeRelogio(now))
    return await use_case.execute(USUARIO, FUSO)


async def _add_points(points: FakePontuacao, weight: int, day: str) -> None:
    await points.registrar(PontoEvento.criar(USUARIO, uuid4(), PesoTarefa(weight), day))


async def test_pessoa_sem_historico_recebe_zeros_e_meta_sugerida_sem_gravar() -> None:
    points, days, streaks = FakePontuacao(), FakeDias(), _Streaks()

    assert await _show(points, days, streaks) == ProgressSummary(0, 10, 0, 0, 0)
    assert days.dias == {}
    assert streaks.states == {}


async def test_soma_o_dia_com_a_meta_escolhida_e_as_sequencias() -> None:
    points, days = FakePontuacao(), FakeDias()
    await _add_points(points, 3, HOJE.isoformat())
    await _add_points(points, 5, HOJE.isoformat())
    await _add_points(points, 5, "2026-12-11")
    await days.definir_meta(USUARIO, HOJE, 7)
    streaks = _Streaks({USUARIO: EstadoSequencia(atual=2, maior=4)})

    assert await _show(points, days, streaks) == ProgressSummary(8, 7, 2, 2, 4)


async def test_meta_sugerida_vem_dos_dias_fechados() -> None:
    days = FakeDias()
    await days.fechar(Dia(USUARIO, date(2026, 12, 11), meta=10, pontos=4, fechado_em=AGORA))

    summary = await _show(FakePontuacao(), days, _Streaks())

    assert summary.daily_goal == 4


async def test_hoje_e_o_dia_do_fuso_da_pessoa() -> None:
    points = FakePontuacao()
    await _add_points(points, 3, "2026-12-11")
    virada = datetime(2026, 12, 12, 2, 0, tzinfo=UTC)  # 23h do dia 11 em São Paulo

    summary = await _show(points, FakeDias(), _Streaks(), virada)

    assert summary.points_today == 3
