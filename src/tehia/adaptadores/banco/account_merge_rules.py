"""O que a junção de contas faz com cada coluna que aponta para uma pessoa.

Tabela nova entra aqui (e em ``account_merge``) ou o teste de inventário quebra.
"""

from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import Final


class MergeRule(StrEnum):
    IDENTITY = "identity"
    """A própria conta: a absorvida é apagada; o telefone passa se faltar."""
    MOVE = "move"
    UNION = "union"
    """Passa para a sobrevivente resolvendo o conflito de chave."""
    DISCARD = "discard"
    KEEP = "keep"
    """Não muda: não depende de qual conta sobrevive."""


Column = tuple[str, str]

_RULES: Final[dict[Column, MergeRule]] = {
    ("usuarios", "id"): MergeRule.IDENTITY,
    ("usuarios", "telefone"): MergeRule.IDENTITY,
    ("acessos", "usuario_id"): MergeRule.MOVE,
    ("sessoes_web", "usuario_id"): MergeRule.MOVE,
    ("tarefas", "usuario_id"): MergeRule.MOVE,
    ("pontos_eventos", "usuario_id"): MergeRule.MOVE,
    ("eventos", "usuario_id"): MergeRule.MOVE,
    ("desafios", "dono_id"): MergeRule.MOVE,
    ("desafios", "criador_id"): MergeRule.MOVE,
    ("cobrancas", "usuario_id"): MergeRule.MOVE,
    ("dias", "usuario_id"): MergeRule.UNION,
    ("sequencias", "usuario_id"): MergeRule.UNION,
    ("apelidos", "usuario_id"): MergeRule.UNION,
    ("participacoes", "usuario_id"): MergeRule.UNION,
    ("marcacoes", "usuario_id"): MergeRule.UNION,
    ("reacoes", "usuario_id"): MergeRule.UNION,
    ("dias_guardados", "usuario_id"): MergeRule.UNION,
    ("desafios_gratis", "usuario_id"): MergeRule.UNION,
    ("salas_presencas", "usuario_id"): MergeRule.UNION,
    ("salas_avisos_ligados", "usuario_id"): MergeRule.UNION,
    ("salas_avisos_enviados", "usuario_id"): MergeRule.UNION,
    ("membros", "usuario_id"): MergeRule.UNION,
    ("inscricoes_turma", "usuario_id"): MergeRule.UNION,
    ("fila_espera", "usuario_id"): MergeRule.UNION,
    ("convites", "usuario_id"): MergeRule.UNION,
    ("entradas_convite", "convidado_id"): MergeRule.UNION,
    ("entradas_convite", "convidante_id"): MergeRule.UNION,
    ("consentimentos_bateria", "usuario_id"): MergeRule.UNION,
    ("cards", "user_id"): MergeRule.UNION,
    ("muse_links", "user_id"): MergeRule.UNION,
    ("muse_link_codes", "user_id"): MergeRule.DISCARD,
    ("estado_conversa", "usuario_id"): MergeRule.DISCARD,
    ("perguntas", "usuario_id"): MergeRule.DISCARD,
    ("acoes_desfazer", "usuario_id"): MergeRule.DISCARD,
    ("acoes_executadas", "chave"): MergeRule.DISCARD,
    ("agendamentos", "chave"): MergeRule.DISCARD,
    ("procrastinate_jobs", "args"): MergeRule.DISCARD,
    ("mensagens_pendentes", "remetente"): MergeRule.KEEP,
    # Pedido de um APAGAR já feito: vale pelo número, não pela conta.
    ("apagamentos_canal", "telefone"): MergeRule.KEEP,
    ("whatsapp_link_codes", "user_id"): MergeRule.DISCARD,
    ("whatsapp_link_codes", "phone_user_id"): MergeRule.DISCARD,
    ("whatsapp_link_attempts", "user_id"): MergeRule.DISCARD,
}
MERGE_RULES: Final[Mapping[Column, MergeRule]] = MappingProxyType(_RULES)

# Colunas ``uuid`` que não apontam para uma pessoa.
NOT_A_PERSON: Final[frozenset[Column]] = frozenset(
    {
        ("apagamentos_canal", "id"),
        ("avisos_pagamento", "cobranca_id"),
        ("cobrancas", "desafio_id"),
        ("cobrancas", "id"),
        ("desafios", "id"),
        ("desafios", "proximo_id"),
        ("guildas", "id"),
        ("marcacoes", "id"),
        ("marcacoes", "desafio_id"),
        ("membros", "guilda_id"),
        ("muse_authorization_codes", "link_id"),
        ("muse_links", "id"),
        ("muse_tokens", "link_id"),
        ("participacoes", "desafio_id"),
        ("perguntas", "id"),
        ("pontos_eventos", "id"),
        ("pontos_eventos", "tarefa_id"),
        ("reacoes", "marcacao_id"),
        ("salas_presencas", "desafio_id"),
        ("salas_presencas", "sessao_id"),
        ("salas_sessoes", "desafio_id"),
        ("salas_sessoes", "id"),
        ("tarefas", "id"),
    }
)
