from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from tehia.modulos.captura.dominio.schema_extracao import (
    TarefaExtraida,
    validar_extracao,
)

QUANDO_UTC: datetime = datetime(2027, 1, 2, 9, 0, tzinfo=UTC)


def _item(
    descricao: object = "levar o filho na creche",
    quando: object = QUANDO_UTC,
    peso: object = 3,
) -> dict[str, object]:
    return {"descricao": descricao, "quando": quando, "peso": peso}


def test_item_valido_com_quando_em_utc_e_peso_tres_eh_aceito() -> None:
    tarefas, motivos = validar_extracao([_item()])

    assert motivos == []
    assert tarefas == [
        TarefaExtraida(descricao="Levar o filho na creche", quando=QUANDO_UTC, peso=3)
    ]


def test_descricao_vazia_eh_descartada_com_motivo() -> None:
    tarefas, motivos = validar_extracao([_item(descricao="")])

    assert tarefas == []
    assert len(motivos) == 1
    assert "descricao vazia" in motivos[0]


def test_descricao_acima_de_120_caracteres_eh_descartada_com_motivo() -> None:
    tarefas, motivos = validar_extracao([_item(descricao="x" * 121)])

    assert tarefas == []
    assert len(motivos) == 1
    assert "descricao" in motivos[0]
    assert "120" in motivos[0]


def test_peso_diferente_de_um_tres_ou_cinco_eh_descartado_com_motivo() -> None:
    tarefas, motivos = validar_extracao([_item(peso=2)])

    assert tarefas == []
    assert len(motivos) == 1
    assert "peso" in motivos[0]


def test_quando_sem_fuso_eh_recusado_com_motivo() -> None:
    tarefas, motivos = validar_extracao(
        [_item(quando=datetime(2027, 1, 2, 9, 0))]  # noqa: DTZ001
    )

    assert tarefas == []
    assert len(motivos) == 1
    assert "quando sem fuso" in motivos[0]


def test_quando_em_iso_sem_fuso_eh_recusado_com_motivo() -> None:
    tarefas, motivos = validar_extracao([_item(quando="2027-01-02T09:00:00")])

    assert tarefas == []
    assert len(motivos) == 1
    assert "quando sem fuso" in motivos[0]


def test_quando_em_iso_com_fuso_eh_aceito() -> None:
    tarefas, motivos = validar_extracao([_item(quando="2027-01-02T09:00:00Z")])

    assert motivos == []
    assert len(tarefas) == 1
    assert tarefas[0].quando == QUANDO_UTC


def test_quando_nulo_eh_aceito() -> None:
    tarefas, motivos = validar_extracao([_item(quando=None)])

    assert motivos == []
    assert len(tarefas) == 1
    assert tarefas[0].quando is None


def test_lista_com_doze_itens_validos_devolve_dez_e_um_motivo_para_o_excedente() -> None:
    bruto: list[dict[str, object]] = [_item(descricao=f"tarefa {numero}") for numero in range(12)]

    tarefas, motivos = validar_extracao(bruto)

    assert len(tarefas) == 10
    assert len(motivos) == 1
    assert "excedentes" in motivos[0]


@pytest.mark.parametrize(
    "bruto",
    [
        {"descricao": "não é uma lista"},
        "levar o filho na creche",
        None,
        42,
    ],
)
def test_bruto_que_nao_eh_lista_devolve_vazio_e_um_motivo(bruto: object) -> None:
    tarefas, motivos = validar_extracao(bruto)

    assert tarefas == []
    assert len(motivos) == 1
    assert "lista" in motivos[0]


def test_item_invalido_nao_impede_os_validos_seguintes() -> None:
    tarefas, motivos = validar_extracao([_item(peso=4), _item()])

    assert len(tarefas) == 1
    assert len(motivos) == 1
    assert "item 1" in motivos[0]


def test_tarefa_extraida_eh_imutavel() -> None:
    tarefa = TarefaExtraida(descricao="lavar a louça", quando=QUANDO_UTC, peso=1)

    with pytest.raises(FrozenInstanceError):
        setattr(tarefa, "descricao", "outra tarefa")  # noqa: B010


def test_tarefa_extraida_direta_recusa_descricao_vazia() -> None:
    with pytest.raises(ValueError, match="descricao vazia"):
        TarefaExtraida(descricao="", quando=QUANDO_UTC, peso=3)


def test_tarefa_extraida_direta_recusa_quando_sem_fuso() -> None:
    with pytest.raises(ValueError, match="quando sem fuso"):
        TarefaExtraida(
            descricao="lavar a louça",
            quando=datetime(2027, 1, 2, 9, 0),  # noqa: DTZ001
            peso=3,
        )


def test_descricao_em_minuscula_ganha_inicial_maiuscula() -> None:
    tarefas, motivos = validar_extracao([_item(descricao="ligar para o dentista")])

    assert motivos == []
    assert tarefas[0].descricao == "Ligar para o dentista"


def test_descricao_com_espacos_nas_pontas_eh_aparada_e_capitalizada() -> None:
    assert TarefaExtraida(descricao="  ligar para o dentista \n").descricao == (
        "Ligar para o dentista"
    )


@pytest.mark.parametrize("texto", ["Ligar para o dentista", "[TELEFONE] ligar", "[EMAIL] enviar"])
def test_descricao_que_ja_comeca_em_maiuscula_ou_colchete_nao_muda(texto: str) -> None:
    assert TarefaExtraida(descricao=texto).descricao == texto


def test_limite_de_120_caracteres_continua_valendo_apos_capitalizar() -> None:
    assert len(TarefaExtraida(descricao="a" * 120).descricao) == 120
    with pytest.raises(ValueError, match="120"):
        TarefaExtraida(descricao="a" * 121)
