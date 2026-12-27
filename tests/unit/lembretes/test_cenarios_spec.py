"""Cenários da spec do lembrete no worker: job, motor, fluxo e canal fake (sem número real).

Recuperação de atrasos está em ``test_recuperacao.py``.
"""

from datetime import timedelta
from uuid import UUID

import pytest
from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa
from tehia.modulos.conversa.textos.carregador import Textos


async def _primeiro_toque(cenario: CenarioLembrete, texto: str = "pagar boleto") -> UUID:
    tarefa = await cenario.criar_tarefa(texto)
    await cenario.disparar(tarefa, cenario.relogio.agora())
    return tarefa


async def _rodar_agendado(cenario: CenarioLembrete, chave: str) -> None:
    cenario.ir_para(cenario.quando_agendado(chave))
    await cenario.executar_agendado(chave)


def _sem_ia(cenario: CenarioLembrete) -> bool:
    return cenario.ia.chamadas == [] and cenario.extrator.chamadas == []


async def test_fiz_antes_do_segundo_toque_impede_o_restante() -> None:
    cenario = CenarioLembrete()
    tarefa = await _primeiro_toque(cenario)

    await cenario.responder("1")
    await _rodar_agendado(cenario, f"lembrete.{tarefa}.2")  # job que tivesse escapado

    assert len(cenario.canal.perguntas_feitas) == 1
    assert cenario.tarefas.tarefas[0].status is StatusTarefa.FEITA
    assert cenario.canal.mensagens_enviadas[-1][1] == Textos.carregar().textos[
        "pontuacao.progresso"
    ].format(pontos="1", meta="10")
    assert _sem_ia(cenario)


async def test_fiz_por_voto_de_enquete_conclui_a_tarefa() -> None:
    cenario = CenarioLembrete()
    await _primeiro_toque(cenario)

    await cenario.vote("1")

    assert cenario.tarefas.tarefas[0].status is StatusTarefa.FEITA
    assert cenario.chaves_pendentes() == set()


async def test_tres_toques_e_nenhum_quarto() -> None:
    cenario = CenarioLembrete()
    tarefa = await _primeiro_toque(cenario)

    await _rodar_agendado(cenario, f"lembrete.{tarefa}.2")
    await _rodar_agendado(cenario, f"lembrete.{tarefa}.3")

    assert [pergunta[3] for pergunta in cenario.canal.perguntas_feitas] == [
        ("Fiz", "Adiar 15 min", "Hoje não")
    ] * 3
    assert cenario.canal.mensagens_enviadas == []
    assert f"lembrete.{tarefa}.4" not in cenario.chaves_pendentes()


async def test_adiar_desloca_15_minutos_sem_passar_de_tres_envios() -> None:
    cenario = CenarioLembrete()
    tarefa = await _primeiro_toque(cenario)

    for toque in (2, 3):
        pedido_em = cenario.relogio.agora()
        await cenario.responder("2")
        chave = f"lembrete.{tarefa}.{toque}.adiado"
        assert cenario.quando_agendado(chave) == pedido_em + timedelta(minutes=15)
        await _rodar_agendado(cenario, chave)
    await cenario.responder("2")

    assert len(cenario.canal.perguntas_feitas) == 3
    textos = Textos.carregar().textos
    assert cenario.canal.mensagens_enviadas[-1][1] == textos["lembrete.sem_mais_toques"]
    assert _sem_ia(cenario)


async def test_hoje_nao_encerra_a_ocorrencia() -> None:
    cenario = CenarioLembrete()
    tarefa = await _primeiro_toque(cenario)

    await cenario.responder("3")
    await _rodar_agendado(cenario, f"lembrete.{tarefa}.2")

    assert len(cenario.canal.perguntas_feitas) == 1
    assert cenario.tarefas.tarefas[0].status is StatusTarefa.PENDENTE
    assert cenario.canal.mensagens_enviadas[-1][1] == Textos.carregar().textos["lembrete.hoje_nao"]
    assert _sem_ia(cenario)


@pytest.mark.parametrize(
    ("parametro", "intervalo", "evento"),
    [
        ("60", 60, "lembrete.ritmo_reduzido"),
        (None, 30, "lembrete.ritmo_sem_parametro"),
        ("10", 30, "lembrete.ritmo_sem_parametro"),
        ("muito", 30, "lembrete.ritmo_sem_parametro"),
    ],
)
async def test_duas_ausencias_reduzem_o_ritmo_so_com_parametro_valido(
    parametro: str | None, intervalo: int, evento: str
) -> None:
    config = {} if parametro is None else {"lembrete.intervalo_reduzido_minutos": parametro}
    cenario = CenarioLembrete(config)
    for texto in ("primeira", "segunda"):
        ignorada = await _primeiro_toque(cenario, texto)
        await _rodar_agendado(cenario, f"lembrete.{ignorada}.2")
        await _rodar_agendado(cenario, f"lembrete.{ignorada}.3")
        cenario.ir_para(cenario.relogio.agora() + timedelta(hours=1))

    enviado_em = cenario.relogio.agora()
    atual = await _primeiro_toque(cenario, "terceira")

    proximo = cenario.quando_agendado(f"lembrete.{atual}.2")
    assert proximo == enviado_em + timedelta(minutes=intervalo)
    assert evento in cenario.tipos_de_evento()


async def test_pausa_suprime_o_toque_agendado_sem_ia() -> None:
    cenario = CenarioLembrete()
    tarefa = await _primeiro_toque(cenario)
    await cenario.pausar()

    await _rodar_agendado(cenario, f"lembrete.{tarefa}.2")

    assert len(cenario.canal.perguntas_feitas) == 1
    assert f"lembrete.{tarefa}.3" not in cenario.chaves_pendentes()
    assert "proativo.suprimido" in cenario.tipos_de_evento()
    assert _sem_ia(cenario)
