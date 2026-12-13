import json
from pathlib import Path

from tehia.adaptadores.evolution.normalizador import normalizar
from tehia.shared.portas.canal import Ignorada, RespostaOpcao

FIXTURES = Path(__file__).parent / "fixtures"


def _carregar(nome: str) -> dict[str, object]:
    dados = json.loads((FIXTURES / nome).read_text())
    assert isinstance(dados, dict)
    return dados


def test_voto_devolve_resposta_opcao_com_indice_sem_texto_livre() -> None:
    resultado = normalizar(_carregar("voto_opcao.json"))
    assert resultado == RespostaOpcao(opcao_id="2", texto="")


def test_voto_retirado_e_ignorado() -> None:
    assert isinstance(normalizar(_carregar("voto_retirado.json")), Ignorada)


def test_voto_trocado_e_ignorado() -> None:
    assert isinstance(normalizar(_carregar("voto_trocado.json")), Ignorada)


def test_voto_sem_atualizacoes_e_ignorado() -> None:
    payload: dict[str, object] = {"type": "poll_vote", "data": {"pollUpdates": []}}
    assert isinstance(normalizar(payload), Ignorada)


def test_voto_com_indice_invalido_e_ignorado() -> None:
    payload = _carregar("voto_opcao.json")
    payload["data"] = {"pollUpdates": [{"vote": {"selectedOptions": [{"index": "x"}]}}]}
    assert isinstance(normalizar(payload), Ignorada)
