"""Voto de enquete no formato do evento ``messages.upsert`` (suposto, ver ``voto.py``)."""

import json
from pathlib import Path

import pytest

from tehia.adaptadores.evolution.normalizador import normalizar, origem_voto
from tehia.adaptadores.evolution.voto import opcao_votada
from tehia.shared.portas.canal import Ignorada, RespostaOpcao

FIXTURE = Path(__file__).parent / "fixtures" / "voto_upsert.json"


def _payload() -> dict[str, object]:
    dados = json.loads(FIXTURE.read_text())
    assert isinstance(dados, dict)
    return dados


def test_voto_devolve_o_rotulo_e_a_origem() -> None:
    assert normalizar(_payload()) == RespostaOpcao(opcao_id="Fiz", texto="")
    assert origem_voto(_payload()) == ("5511999999999@s.whatsapp.net", "msg_voto_upsert_1")


@pytest.mark.parametrize(
    "escolhidas",
    [[], ["Fiz", "Hoje não"], [{"type": "Buffer", "data": [1, 2]}], [""], None],
    ids=["retirado", "duas", "nao-decifrado", "vazio", "ausente"],
)
def test_voto_sem_opcao_unica_legivel_e_descartado(escolhidas: object) -> None:
    mensagem: dict[str, object] = {"pollUpdateMessage": {"vote": {"selectedOptions": escolhidas}}}
    assert opcao_votada(mensagem) is None
    payload = _payload()
    dados = payload["data"]
    assert isinstance(dados, dict)
    dados["message"] = mensagem
    assert isinstance(normalizar(payload), Ignorada)
