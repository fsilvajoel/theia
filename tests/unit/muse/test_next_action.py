"""Regra da próxima ação: atrasadas e de hoje, depois sem data, nunca futuras."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from tests.fakes.captura import FakeRepositorioTarefas
from tests.fakes.fake_relogio import FakeRelogio

from tehia.modulos.captura.tarefa.casos_de_uso.next_action import NextActionUseCase
from tehia.modulos.captura.tarefa.dominio.next_action import pick_next_action
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    Origem,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.shared.ids import UsuarioId

AGORA = datetime(2026, 12, 12, 15, 0, tzinfo=UTC)
FUSO = "America/Sao_Paulo"
USUARIO = UsuarioId(uuid4())


def _tarefa(
    texto: str,
    quando: datetime | None = None,
    criada_em: datetime = AGORA,
    status: StatusTarefa = StatusTarefa.PENDENTE,
) -> Tarefa:
    return Tarefa(TarefaId(uuid4()), USUARIO, texto, Origem.TEXTO, status, 1, quando, criada_em)


def _escolha(*tarefas: Tarefa, agora: datetime = AGORA) -> str | None:
    tarefa = pick_next_action(tarefas, agora, FUSO)
    return None if tarefa is None else tarefa.texto


def test_atrasada_vem_antes_da_de_hoje_e_da_sem_data() -> None:
    sem_data = _tarefa("sem data", criada_em=AGORA - timedelta(days=30))
    hoje = _tarefa("hoje", AGORA)
    atrasada = _tarefa("atrasada", AGORA - timedelta(days=2))

    assert _escolha(sem_data, hoje, atrasada) == "atrasada"


def test_de_hoje_vence_a_sem_data_mesmo_mais_tarde_no_dia() -> None:
    assert _escolha(_tarefa("sem data"), _tarefa("hoje", AGORA + timedelta(hours=8))) == "hoje"


def test_sem_data_sai_pela_criacao() -> None:
    nova = _tarefa("nova")
    antiga = _tarefa("antiga", criada_em=AGORA - timedelta(days=1))

    assert _escolha(nova, antiga) == "antiga"


def test_futura_nunca_e_escolhida() -> None:
    assert _escolha(_tarefa("amanhã", AGORA + timedelta(days=1))) is None


def test_vazio_e_concluidas() -> None:
    assert _escolha() is None
    assert _escolha(_tarefa("feita", AGORA, status=StatusTarefa.FEITA)) is None


def test_virada_do_dia_no_fuso_da_pessoa() -> None:
    # 01h UTC do dia 13 ainda é dia 12 em São Paulo.
    tarefa = _tarefa("amanhã lá", datetime(2026, 12, 13, 12, 0, tzinfo=UTC))
    noite = datetime(2026, 12, 13, 2, 0, tzinfo=UTC)
    madrugada = datetime(2026, 12, 13, 4, 0, tzinfo=UTC)

    assert _escolha(tarefa, agora=noite) is None
    assert _escolha(tarefa, agora=madrugada) == "amanhã lá"


async def test_caso_de_uso_le_as_pendentes_da_pessoa() -> None:
    tarefas = FakeRepositorioTarefas()
    nova = NovaTarefa(texto="pagar conta", origem=Origem.TEXTO, peso=3, quando=None)
    await tarefas.criar(USUARIO, [nova], AGORA)
    caso = NextActionUseCase(tarefas, FakeRelogio(AGORA))

    escolhida = await caso.execute(USUARIO, FUSO)

    assert escolhida is not None
    assert escolhida.texto == "pagar conta"
    assert await caso.execute(UsuarioId(uuid4()), FUSO) is None
