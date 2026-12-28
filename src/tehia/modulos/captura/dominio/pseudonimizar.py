"""Pseudonimização do texto e renderização dos prompts de extração e revisão de tarefas.

Telefone e e-mail do texto da pessoa viram marcadores antes de qualquer envio
à IA. Os prompts são versionados, moram em ``prompts/`` (``extrair_tarefas.md``
e ``revisar_tarefas.md``) e são lidos ao lado do pacote via ``Path(__file__)``
(mesmo padrão do ``pt_br.toml``).
"""

import json
import re
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida

VERSAO_PROMPT = "v2"
VERSAO_PROMPT_REVISAO = "rev-v1"

_PASTA_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
_ARQUIVO_PROMPT = _PASTA_PROMPTS / "extrair_tarefas.md"
_ARQUIVO_PROMPT_REVISAO = _PASTA_PROMPTS / "revisar_tarefas.md"
_MARCADOR = re.compile(r"\{(agora_iso|fuso|pendentes|texto)\}")

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TELEFONE = re.compile(
    r"(?<![\w-])(?:\+?55[\s-]?)?(?:\(\d{2}\)|\d{2})?[\s-]?9?\d{4}[\s-]?\d{4}(?![\w-])"
)


def pseudonimizar(texto: str) -> str:
    """Troca e-mails por ``[EMAIL]`` e telefones por ``[TELEFONE]``."""
    sem_email = _EMAIL.sub("[EMAIL]", texto)
    return _TELEFONE.sub("[TELEFONE]", sem_email)


def _lista_em_json(pendentes: Sequence[TarefaExtraida], fuso: str) -> str:
    """Serializa a lista pendente, pseudonimizada e com as datas no fuso da pessoa."""
    zona = ZoneInfo(fuso)
    itens = [
        {
            "descricao": pseudonimizar(tarefa.descricao),
            "quando": None if tarefa.quando is None else tarefa.quando.astimezone(zona).isoformat(),
            "peso": tarefa.peso,
        }
        for tarefa in pendentes
    ]
    return json.dumps(itens, ensure_ascii=False)


def renderizar_prompt(
    texto: str, agora: datetime, fuso: str, pendentes: Sequence[TarefaExtraida] = ()
) -> str:
    """Monta o prompt com o texto já pseudonimizado.

    Com ``pendentes``, monta o prompt de revisão da lista. ``agora`` precisa ter
    fuso. Os marcadores são trocados numa única passada, para que chaves como
    ``{fuso}`` vindas da pessoa (na mensagem ou na lista) não sejam reinterpretadas.
    """
    if agora.tzinfo is None or agora.utcoffset() is None:
        raise ValueError("agora sem fuso horário: informe data e hora com fuso")
    arquivo = _ARQUIVO_PROMPT
    valores = {"agora_iso": agora.isoformat(), "fuso": fuso, "texto": pseudonimizar(texto)}
    if pendentes:
        arquivo = _ARQUIVO_PROMPT_REVISAO
        valores["pendentes"] = _lista_em_json(pendentes, fuso)
    modelo = arquivo.read_text(encoding="utf-8")
    return _MARCADOR.sub(lambda achado: valores.get(achado[1], achado[0]), modelo)
