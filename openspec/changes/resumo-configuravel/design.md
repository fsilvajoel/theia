## Decisões

- Ligado/desligado reaproveita `usuarios.resumo_noturno`. Colunas novas: `resumo_horario`, `resumo_perguntado_em`, `resumo_ultimo_dia`.
- "Perguntado" é marcado por um UPDATE atômico, só por quem vai mostrar a pergunta. Quem já escolheu (horário ou desligado) não é perguntado.
- No jogo único, o dia do envio vem de `dia_a_fechar(agora, fuso, horario)`, com a mesma janela de 2 horas. A reserva é `resumo_ultimo_dia`. O caminho antigo (sem jogo único) não muda.
- O resumo retrata o dia até o momento do envio. Dia sem nada no horário escolhido ainda pode receber o resumo dentro da janela de 2 horas.
- WhatsApp, conta existente: a linha entra depois da resposta, na mesma transação, sem estado nem enquete.
- WhatsApp, conta nova: a pergunta é uma mensagem ao final do onboarding, sem esperar resposta, para não prender a primeira tarefa.
- A pergunta só existe com `FECHAMENTO_ATIVO` e jogo único ligados.
