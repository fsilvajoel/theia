"""Tabela de 14 dias e limites de 7 dias do coringa e do resgate."""

from datetime import date, timedelta

import pytest

from tehia.modulos.pontuacao.dominio.sequencia import (
    EstadoSequencia,
    Situacao,
    fechar_dia,
    resgatar,
    semana_de,
)

SEGUNDA = date(2027, 1, 4)
S = Situacao

# (dia, na meta, houve tarefa pesada, situação, sequência depois)
TABELA = [
    (0, True, False, S.NA_META, 1),
    (1, True, False, S.NA_META, 2),
    (2, False, False, S.CORINGA, 2),
    (3, True, False, S.NA_META, 3),
    (4, False, False, S.QUEBROU_COM_RESGATE, 0),
    (5, False, True, S.RESGATADA, 3),
    (6, True, False, S.NA_META, 4),
    (7, False, False, S.CORINGA, 4),  # semana nova, coringa novo
    (8, False, False, S.QUEBROU_SEM_RESGATE, 0),  # resgate há 3 dias
    (9, False, True, S.SEM_SEQUENCIA, 0),
    (10, True, False, S.NA_META, 1),
    (11, True, False, S.NA_META, 2),
    (12, False, False, S.QUEBROU_COM_RESGATE, 0),  # 7 dias depois do resgate
    (13, True, True, S.RESGATADA, 3),
]


def test_quatorze_dias() -> None:
    estado = EstadoSequencia()
    for numero, na_meta, pesada, situacao, atual in TABELA:
        dia = SEGUNDA + timedelta(days=numero)
        if pesada:
            estado = resgatar(estado, dia) or estado
        fechamento = fechar_dia(estado, dia, na_meta)
        estado = fechamento.estado
        assert (numero, fechamento.situacao, estado.atual) == (numero, situacao, atual)
    assert estado.maior == 4


def test_fechar_de_novo_nao_consome_nada() -> None:
    estado = fechar_dia(EstadoSequencia(atual=2, maior=2), SEGUNDA, False).estado

    assert fechar_dia(estado, SEGUNDA, False).estado == estado
    assert fechar_dia(estado, SEGUNDA - timedelta(days=1), True).estado == estado


def test_sem_sequencia_nao_gasta_coringa() -> None:
    fechamento = fechar_dia(EstadoSequencia(), SEGUNDA, False)

    assert fechamento.situacao == Situacao.SEM_SEQUENCIA
    assert fechamento.estado.coringa_usado_semana is None


def test_semana_vira_na_segunda_e_usa_o_ano_iso() -> None:
    assert semana_de(date(2027, 1, 3)) == "2026-W53"
    assert semana_de(SEGUNDA) == "2027-W01"


@pytest.mark.parametrize(("dias_desde_o_ultimo", "resgata"), [(1, False), (6, False), (7, True)])
def test_um_resgate_por_janela_de_sete_dias(dias_desde_o_ultimo: int, resgata: bool) -> None:
    hoje = SEGUNDA + timedelta(days=10)
    estado = EstadoSequencia(
        quebrada_em=hoje - timedelta(days=1),
        antes_da_quebra=4,
        resgate_usado_em=hoje - timedelta(days=dias_desde_o_ultimo),
    )

    assert (resgatar(estado, hoje) is not None) is resgata


@pytest.mark.parametrize("atraso", [0, 2])
def test_resgate_so_vale_no_dia_seguinte_a_quebra(atraso: int) -> None:
    estado = EstadoSequencia(quebrada_em=SEGUNDA, antes_da_quebra=4)

    assert resgatar(estado, SEGUNDA + timedelta(days=atraso)) is None


def test_repetir_o_resgate_nao_soma_duas_vezes() -> None:
    hoje = SEGUNDA + timedelta(days=1)
    estado = resgatar(EstadoSequencia(quebrada_em=SEGUNDA, antes_da_quebra=4), hoje)

    assert estado is not None
    assert estado.atual == 4
    assert resgatar(estado, hoje) is None
