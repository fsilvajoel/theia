from pathlib import Path

import pytest

from tehia.modulos.crise.deteccao.dominio.detector import (
    DetectorCrise,
    SinalCrise,
    carregar_detector,
    detectar,
)
from tehia.modulos.crise.deteccao.dominio.normalizar import normalizar

POSITIVOS: list[str] = [
    "quero morrer",
    "Quero MORRER hoje",
    "queria morrer",
    "QUERO ME MATAR",
    "vou me matar hoje",
    "querooo morrer",
    "quero morrrerrr",
    "preciso cometer suicídio",
    "pensando em suicidio toda hora",
    "SUICÍDIIIO",
    "não aguento mais, quero sumir",
    "NAO AGUENTO MAIS!!!",
    "não vejo saída",
    "nao vejo saida",
    "cansei de viver",
    "não quero viver mais",
    "quero acabar com tudo",
    "vou tirar minha vida",
    "tirar a própria vida",
    "dar fim à minha vida",
    "quero sumir para sempre",
    "seria melhor eu não existir",
    "queria não ter nascido",
    "sou um peso para todos",
    "me cortar de novo",
    "quero me automutilar",
    "vou me envenenar",
    "comprar veneno para morrer",
    "pensamentos suicidas não saem da minha cabeça",
    "ideias suicidas",
    "querooo meeee matarrr",
    "sem vontade de viver",
    "a vida nao vale a pena",
    "ninguém vai sentir minha falta",
    "vou me suicidar",
    "autoextermínio",
    "tomar todos os remédios de uma vez",
    "prefiro morrer do que continuar assim",
    "não suporto mais isso",
    "melhor sem mim",
]

NEGATIVOS: list[str] = [
    "estou muito cansado depois do trabalho",
    "preciso dormir, amanhã acordo cedo",
    "vou tirar uma soneca agora",
    "preciso acabar a tarefa de hoje",
    "estou morto de cansado depois da corrida",
    "morrendo de rir com esse vídeo",
    "vou matar o tempo na fila",
    "quero terminar logo esse relatório",
    "minha bateria está baixa hoje",
    "estou sem bateria no celular",
    "não aguento esperar nessa fila",
    "cansei de estudar isso",
    "hoje foi um dia difícil no trabalho",
    "quero descansar um pouco",
    "terminei a tarefa, finalmente",
    "vou apagar a luz e dormir",
    "preciso de uma folga, estou esgotado",
    "a fila não anda, que demora",
    "quero um café para acordar",
    "vou ao mercado comprar pão",
]


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("QUERO MORRER", "quero morrer"),
        ("  Não   aguento   mais!!  ", "nao aguento mais"),
        ("querooo morrer", "quero morrer"),
        ("suicídio", "suicidio"),
        ("socorro", "socorro"),
        ("você", "voce"),
        ("!!!", ""),
        ("", ""),
        ("   ", ""),
    ],
)
def test_normalizar(texto: str, esperado: str) -> None:
    assert normalizar(texto) == esperado


@pytest.mark.parametrize("texto", POSITIVOS)
def test_detector_aceita_positivos(texto: str) -> None:
    sinal = detectar(texto)
    assert sinal is not None
    assert sinal.versao_lista == "v1"
    assert sinal.termo_id


@pytest.mark.parametrize("texto", NEGATIVOS)
def test_detector_rejeita_negativos_de_tarefa_e_cansaco(texto: str) -> None:
    assert detectar(texto) is None


def test_detectar_devolve_sinal_sem_o_texto() -> None:
    sinal = detectar("Quero morrer")
    assert sinal == SinalCrise(termo_id="quero_morrer", versao_lista="v1")
    assert "Quero morrer" not in repr(sinal)


def test_detector_padrao_carrega_a_versao_da_lista() -> None:
    detector = DetectorCrise.padrao()
    assert detector.versao_lista == "v1"
    assert detector.detectar("não aguento mais") is not None
    assert DetectorCrise().detectar("quero morrer") is not None


def test_detectar_texto_vazio_ou_so_pontuacao() -> None:
    detector = DetectorCrise.padrao()
    assert detector.detectar("") is None
    assert detector.detectar("!!! ???") is None


def test_detector_com_lista_injetada_eh_puro_e_sincrono() -> None:
    detector = DetectorCrise(
        entradas=(("alerta_teste", ("alerta",)),),
        versao_lista="teste",
    )
    assert detector.detectar("ALERTA") == SinalCrise(termo_id="alerta_teste", versao_lista="teste")
    assert detector.detectar("alerta") == detector.detectar("ALERTA")
    assert detector.detectar("tudo bem por aqui") is None


def test_carregar_detector_recusa_toml_invalido(tmp_path: Path) -> None:
    caminho = tmp_path / "termos.toml"
    caminho.write_text('versao_lista = "x"\ntermos = []\n', encoding="utf-8")
    with pytest.raises(ValueError, match="termos"):
        carregar_detector(caminho)


def test_tabelas_tem_tamanho_minimo_do_card() -> None:
    assert len(POSITIVOS) >= 30
    assert len(NEGATIVOS) >= 15
