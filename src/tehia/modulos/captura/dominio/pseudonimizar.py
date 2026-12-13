"""Pseudonimização do texto e renderização do prompt de extração de tarefas.

Telefone e e-mail do texto da pessoa viram marcadores antes de qualquer envio
à IA. O prompt é versionado e mora em ``prompts/extrair_tarefas.md``, lido ao
lado do pacote via ``Path(__file__)`` (mesmo padrão do ``pt_br.toml``).
"""

import re
from datetime import datetime
from pathlib import Path

VERSAO_PROMPT = "v1"

_ARQUIVO_PROMPT = Path(__file__).resolve().parent.parent / "prompts" / "extrair_tarefas.md"

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TELEFONE = re.compile(
    r"(?<![\w-])(?:\+?55[\s-]?)?(?:\(\d{2}\)|\d{2})?[\s-]?9?\d{4}[\s-]?\d{4}(?![\w-])"
)


def pseudonimizar(texto: str) -> str:
    """Troca e-mails por ``[EMAIL]`` e telefones por ``[TELEFONE]``."""
    sem_email = _EMAIL.sub("[EMAIL]", texto)
    return _TELEFONE.sub("[TELEFONE]", sem_email)


def renderizar_prompt(texto: str, agora: datetime, fuso: str) -> str:
    """Monta o prompt com o texto já pseudonimizado.

    ``agora`` precisa ter fuso. O texto é inserido por último, para que chaves
    como ``{fuso}`` vindas da pessoa não sejam reinterpretadas.
    """
    if agora.tzinfo is None or agora.utcoffset() is None:
        raise ValueError("agora sem fuso horário: informe data e hora com fuso")
    modelo = _ARQUIVO_PROMPT.read_text(encoding="utf-8")
    return (
        modelo.replace("{agora_iso}", agora.isoformat())
        .replace("{fuso}", fuso)
        .replace("{texto}", pseudonimizar(texto))
    )
