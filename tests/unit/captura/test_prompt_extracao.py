from datetime import datetime, timedelta, timezone

from tehia.modulos.captura.dominio.pseudonimizar import (
    VERSAO_PROMPT,
    pseudonimizar,
    renderizar_prompt,
)
from tehia.modulos.captura.dominio.schema_extracao import validar_extracao

FUSO_SP = timezone(timedelta(hours=-3))
AGORA = datetime(2026, 12, 11, 10, 0, tzinfo=FUSO_SP)

SNAPSHOT = """\
[extrair_tarefas v1]
Você ajuda a Tehia, uma secretária digital acolhedora no WhatsApp, a separar em tarefas \
o que a pessoa escreveu. Seja gentil e direto, sem cobrança e sem culpa.

Agora é 2026-12-11T10:00:00-03:00 (fuso America/Sao_Paulo).

Regras:
- Responda somente com JSON: uma lista de até 10 tarefas.
- Cada tarefa tem "descricao" (1 a 120 caracteres, frase curta), "quando" e "peso".
- "quando" é data e hora em ISO 8601 COM fuso (por exemplo -03:00), \
ou null se o texto não diz quando.
- "peso" é 1 (leve), 3 (média) ou 5 (pesada).
- Resolva datas relativas ("amanhã", "sexta") a partir de "Agora".
- Marcadores como [TELEFONE] e [EMAIL] escondem dados pessoais: \
mantenha-os como estão, sem tentar adivinhar o valor.
- Não escreva nada sobre saúde, diagnóstico, remédio ou humor, e não prometa tratar nada.

Exemplo: com agora em 2026-12-11T10:00:00-03:00, o texto "amanhã 9h ligar para o dentista" vira
[{"descricao": "ligar para o dentista", "quando": "2026-12-12T09:00:00-03:00", "peso": 1}]

Texto da pessoa:
\"\"\"
comprar pão e ligar [TELEFONE]
\"\"\"
"""


def test_snapshot_do_prompt_renderizado() -> None:
    prompt = renderizar_prompt("comprar pão e ligar 11 98765-4321", AGORA, "America/Sao_Paulo")
    assert prompt == SNAPSHOT


def test_versao_do_prompt() -> None:
    assert VERSAO_PROMPT == "v1"


def test_exemplo_amanha_9h_e_iso_com_fuso() -> None:
    prompt = renderizar_prompt("x", AGORA, "America/Sao_Paulo")
    assert '"amanhã 9h' in prompt
    exemplo = '[{"descricao": "ligar para o dentista", "quando": "2026-12-12T09:00:00-03:00"'
    assert exemplo in prompt
    tarefas, motivos = validar_extracao(
        [{"descricao": "ligar para o dentista", "quando": "2026-12-12T09:00:00-03:00", "peso": 1}]
    )
    assert motivos == []
    assert tarefas[0].quando == datetime(2026, 12, 12, 9, 0, tzinfo=FUSO_SP)


def test_telefone_vira_marcador() -> None:
    for telefone in ("11 98765-4321", "(11) 98765-4321", "+55 11 98765-4321", "11987654321"):
        assert pseudonimizar(f"ligar {telefone} hoje") == "ligar [TELEFONE] hoje"


def test_email_vira_marcador() -> None:
    assert pseudonimizar("mandar para ana.silva+x@exemplo.com.br") == "mandar para [EMAIL]"


def test_texto_sem_dados_pessoais_fica_igual() -> None:
    assert pseudonimizar("pagar a conta de luz dia 10") == "pagar a conta de luz dia 10"


def test_prompt_nunca_leva_telefone_nem_email() -> None:
    prompt = renderizar_prompt("a@b.com e 21 91234-5678", AGORA, "America/Sao_Paulo")
    assert "a@b.com" not in prompt
    assert "91234-5678" not in prompt
    assert "[EMAIL]" in prompt
    assert "[TELEFONE]" in prompt


def test_chaves_no_texto_nao_sao_reinterpretadas() -> None:
    prompt = renderizar_prompt("{fuso} {agora_iso}", AGORA, "America/Sao_Paulo")
    assert '"""\n{fuso} {agora_iso}\n"""' in prompt


def test_prompt_sem_saude_nem_alegacao_de_tratamento() -> None:
    prompt = renderizar_prompt("x", AGORA, "America/Sao_Paulo").lower()
    for proibida in ("tdah", "trata", "melhora", "sintoma", "culpa" + "da"):
        assert proibida not in prompt.replace("sem culpa", "").replace("prometa tratar", "")
