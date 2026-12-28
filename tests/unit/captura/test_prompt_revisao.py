import json
from datetime import UTC, datetime, timedelta, timezone

from tehia.modulos.captura.dominio.pseudonimizar import (
    VERSAO_PROMPT_REVISAO,
    renderizar_prompt,
)
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida

FUSO_SP = timezone(timedelta(hours=-3))
AGORA = datetime(2026, 12, 11, 10, 0, tzinfo=FUSO_SP)
ZONA = "America/Sao_Paulo"


def _renderizar(texto: str, *pendentes: TarefaExtraida) -> str:
    return renderizar_prompt(texto, AGORA, ZONA, pendentes=pendentes)


def _lista_do_prompt(prompt: str) -> object:
    bloco = prompt.split('Lista pendente (JSON):\n"""\n')[1].split('\n"""')[0]
    lista: object = json.loads(bloco)
    return lista


def test_revisao_leva_versao_data_fuso_lista_e_mensagem() -> None:
    dentista = TarefaExtraida("ir ao dentista", datetime(2026, 12, 15, 12, 0, tzinfo=UTC), 3)
    prompt = _renderizar("dentista às 10:30", dentista, TarefaExtraida("comprar pão"))

    assert VERSAO_PROMPT_REVISAO == "rev-v1"
    assert prompt.startswith("[revisar_tarefas rev-v1]")
    assert "Agora é 2026-12-11T10:00:00-03:00 (fuso America/Sao_Paulo)." in prompt
    assert '{"tarefas": [' in prompt
    assert _lista_do_prompt(prompt) == [
        {"descricao": "Ir ao dentista", "quando": "2026-12-15T09:00:00-03:00", "peso": 3},
        {"descricao": "Comprar pão", "quando": None, "peso": 1},
    ]
    assert prompt.endswith('Mensagem da pessoa:\n"""\ndentista às 10:30\n"""\n')


def test_revisao_pseudonimiza_descricoes_e_mensagem() -> None:
    prompt = _renderizar(
        "o telefone é 11 98765-4321",
        TarefaExtraida("mandar para ana@exemplo.com"),
        TarefaExtraida("ligar 11 91234-5678"),
    )
    for dado in ("98765", "91234", "ana@exemplo.com"):
        assert dado not in prompt
    assert "[EMAIL]" in prompt
    assert "o telefone é [TELEFONE]" in prompt


def test_chaves_na_lista_e_na_mensagem_nao_sao_reinterpretadas() -> None:
    prompt = _renderizar("{pendentes} {fuso}", TarefaExtraida("Ver {texto} e {agora_iso}"))

    assert _lista_do_prompt(prompt) == [
        {"descricao": "Ver {texto} e {agora_iso}", "quando": None, "peso": 1}
    ]
    assert prompt.endswith('"""\n{pendentes} {fuso}\n"""\n')


def test_revisao_sem_saude_nem_alegacao_de_tratamento() -> None:
    prompt = _renderizar("x", TarefaExtraida("y")).lower()
    for proibida in ("tdah", "melhora", "sintoma"):
        assert proibida not in prompt
