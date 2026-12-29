"""Frases inventadas do Anexo B do relatório da conversa no WhatsApp.

Usadas pelo conjunto de conversas e pelo script manual que consulta o modelo real
(``scripts/avaliar_modelos.py``). Nunca colocar aqui texto de gente de verdade.
"""

from typing import Final

LIST_REQUESTS: Final = (
    "Mostra todos os itens da lista",
    "Quero que você liste todas as minhas tarefas",
    "mostra minha lista",
    "me mostra as tarefas",
    "ver lista",
    "ver a lista",
    "lista completa",
    "lista tudo",
    "todas as tarefas",
    "minha lista de tarefas",
    "quais são as minhas tarefas?",
    "quais as tarefas de hoje?",
    "o que tem na lista?",
    "o que eu tenho amanhã?",
    "o que falta fazer hoje?",
    "e os outros 6?",
    "quais são os outros?",
    "mostra o resto",
    "ver mais",
    "tem alguma coisa atrasada?",
    "minha agenda",
    "o que tenho pra fazer",
    "o que ficou pendente?",
    "lista por favor",
    "tehia, minhas tarefas",
)
HELP_REQUESTS: Final = (
    "Me diga seus comandos",
    "quais são os comandos?",
    "quais comandos você tem?",
    "lista de comandos",
    "ajuda aí",
    "me ajuda",
    "preciso de ajuda",
    "help",
    "o que dá pra fazer aqui?",
    "como eu uso isso?",
    "como marco uma tarefa como feita?",
    "como apago uma tarefa?",
    "quem é você?",
    "você é um robô?",
)
PROGRESS_REQUESTS: Final = (
    "meus pontos",
    "quantos dias seguidos?",
    "minha sequência",
    "como estou indo?",
)
CHALLENGE_REQUESTS: Final = ("meu grupo", "como está meu desafio?")
PAUSE_REQUESTS: Final = ("como paro os lembretes?", "para de me mandar mensagem")
CLEAR_ALL_REQUESTS: Final = ("apaga tudo", "limpa a lista")
COMPLAINTS: Final = ("não era isso", "você não me respondeu", "isso não é uma tarefa")
# Tarefas de verdade parecidas com pedidos: nenhuma regra pode pegar.
TASKS: Final = (
    "mostrar o relatório pro chefe",
    "listar os convidados da festa",
    "ver a lista de material escolar",
    "mandar a lista de compras pra Ana",
    "preciso listar as tarefas da equipe",
    "ajudar minha mãe",
    "pedir ajuda pro Pedro",
    "tirar o lixo",
    "comprar pão amanhã 9h",
    "lista de compras: leite, ovos",
    "mostrar a lista pro João",
    "lista de compras",
    "me ajuda a lembrar de pagar a luz",
    "listar tarefas do projeto X",
    "preciso ver a lista de presença",
    "mandar comandos pro técnico",
    "mostrar tudo pra Ana",
    "ver o resto do filme",
    "arrumar a agenda",
    "comprar agenda",
    "o que tenho que levar na viagem",
    "fazer lista",
    "preciso de ajuda com a mudança",
    "parar de fumar",
    "limpar a casa",
    "apagar as luzes",
    "tirar a lista do mural",
)
