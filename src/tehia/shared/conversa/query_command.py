"""Pedido ao próprio bot escrito livremente: "mostra a lista", "quais os comandos".

Só vale a frase inteira: "mostrar o relatório pro chefe" continua sendo tarefa.
"""

import re
from typing import Final, Literal

from tehia.shared.conversa.done_command import fold

Query = Literal["listar", "ajuda"]

_LEAD: Final = r"(?:(?:oi|ola|tehia|por favor|entao|e|agora|ok)[ ,]+)*"
_ASK: Final = (
    r"(?:(?:eu )?(?:quero|queria|gostaria)(?: de)?(?: que voce)? "
    r"|(?:voce )?(?:pode|consegue|poderia) |da pra |preciso )?"
)
_VERB: Final = (
    r"(?:me )?(?:mostra|mostre|mostrar|lista|liste|listar|ver|veja|exibe|exibir|manda|mande"
    r"|envia|envie|diz|diga|dizer|fala|fale|passa|passe|traz|quais(?: sao)?|qual(?: e)?"
    r"|cade|abre|abrir)(?: (?:pra|para) mim)? "
)
_DET: Final = (
    r"(?:(?:todos|todas|tudo|os|as|o|a|meus|minhas|meu|minha|seus|suas|outros|outras"
    r"|esses|essas) )*"
)
_OBJ: Final = (
    r"(?:(?:itens|coisas|tarefas|pendencias) (?:da|na|de|pra|para)(?: minha)?"
    r" (?:lista|hoje|amanha|semana)|lista(?: de tarefas| completa| toda| inteira)?"
    r"|tarefas(?: pendentes)?|pendencias|pendentes|agenda)"
)
_END: Final = (
    r"(?: (?:de|pra|para) (?:hoje|amanha|fazer)| hoje| amanha| por favor| ai| tehia"
    r"| de novo| completa)*"
)

_LIST_PATTERNS: Final = (
    _LEAD + _ASK + f"(?:{_VERB})?" + _DET + _OBJ + _END,
    _LEAD + _ASK + r"(?:me )?(?:mostra|mostre|mostrar|lista|liste|listar|ver|veja) "
    r"(?:o )?(?:tudo|resto|mais|todas|todos|os outros|as outras|de novo)" + _END,
    _LEAD + r"(?:quais (?:sao )?)?(?:os outros|as outras|o resto)(?: \d{1,2})?(?: tarefas| itens)?",
    _LEAD + r"o que (?:eu )?(?:tenho|tem|falta|preciso|ficou|esta)"
    r"(?: (?:na|da)(?: minha)? lista| pendente| atrasado| (?:pra|para) fazer| fazer| pra| para)*"
    r"(?: hoje| amanha| essa semana)?",
    _LEAD + r"(?:tem|tenho) (?:algo|alguma coisa|alguma tarefa|tarefa) "
    r"(?:atrasad[ao]|pendente|(?:pra|para) hoje|hoje)",
)
_HELP_PATTERNS: Final = (
    _LEAD
    + _ASK
    + f"(?:{_VERB})?"
    + _DET
    + r"(?:lista de |lista dos )?comandos"
    + r"(?: (?:que )?(?:voce )?(?:tem|existem|disponiveis|aceita|entende))?"
    + _END,
    _LEAD + r"(?:me ajuda|me ajude|ajuda|preciso de ajuda|quero ajuda|help|menu|opcoes"
    r"|instrucoes)(?: ai| por favor| tehia)*",
    _LEAD + r"o que (?:voce|vc|a tehia) (?:faz|sabe fazer|pode fazer|consegue fazer)",
    _LEAD + r"o que (?:da|posso|eu posso)(?: pra| para)? fazer(?: aqui| por aqui| com voce)?",
    _LEAD + r"como (?:funciona|(?:eu )?(?:uso|usar|te uso)|(?:voce|isso|a tehia) funciona)"
    r"(?: isso| voce| aqui| a tehia)*",
    _LEAD + r"quem e voce",
    _LEAD + r"(?:voce|vc) e (?:um robo|um bot|uma ia|gente|humana?)",
    _LEAD + r"como (?:eu )?(?:marco|concluo|apago|tiro|removo|anoto|crio|mudo|desfaco|adio)"
    r"(?: uma| a| as)? tarefas?(?: como feita)?",
)

_QUERIES: Final[tuple[tuple[Query, re.Pattern[str]], ...]] = (
    ("listar", re.compile("|".join(f"(?:{p})" for p in _LIST_PATTERNS))),
    ("ajuda", re.compile("|".join(f"(?:{p})" for p in _HELP_PATTERNS))),
)


def parse_query(text: str) -> Query | None:
    """Nome do fluxo pedido; ``None`` se a mensagem inteira não é um pedido ao bot."""
    folded = fold(text).replace("?", "").strip()
    return next((name for name, pattern in _QUERIES if pattern.fullmatch(folded)), None)
