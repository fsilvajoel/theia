# Decisões da onda 6

Registro das pendências de produto decididas para a próxima onda do MVP. O Joel delegou as decisões a um revisor e vai acompanhar pelo resultado. Quem decide o que muda no produto é o Joel: ele pode reverter qualquer item.

## Decisões

| # | Tema | Decisão | Depende do Joel |
|---|---|---|---|
| 1 | Voto real da enquete | `ENQUETE_ATIVA` continua `false` até o voto no número de teste | sim |
| 2 | Textos novos | Entram como estão, com ajuste em "pontos abaixo da meta" (tom sem cobrança). Marcadores "PENDENTE DE APROVAÇÃO" removidos | não |
| 3 | Fila de espera | Vaga gravada no aceite (ao inscrever). Promoção automática: ao abrir vaga, promove o primeiro da fila e avisa. Limite diário vigente | não |
| 4 | Lembrete | Ausência de 30 min após o 3º toque encerra os toques. Atraso de 5 min a 2 h envia "Foi mal, atrasei". Acima de 2 h expira sem enviar | não |
| 5 | Métrica de sucesso | Voltar no 3º dia: quem se cadastrou e respondeu algo no 3º dia | não |
| 6 | Mensagem encaminhada | Texto original guardado na Evolution por 30 dias, com limpeza diária | não |
| 7 | Roteamento por IA | `ROTEAMENTO_IA_ATIVO` fica `false` no dia 1; liga após validar com o número de teste | não |
| 8 | Clarificação conversacional | Fica fora do MVP | não |
| 9 | Espaçamento de envios em massa | Atraso mínimo configurável por variável de ambiente, padrão de 2 s entre mensagens | não |

## Mudam o que o usuário vê

- Texto de pontos abaixo da meta, legenda do dia 21 (com e sem link) e confirmação de bateria revogada.
- Aviso de promoção da fila (texto ainda a conferir) e vaga gravada no aceite.
- Mensagem "Foi mal, atrasei" e fim dos toques após 30 min sem resposta.
- Sem roteamento por IA no dia 1: as respostas vêm só de regras.
- Sem clarificação: entradas ambíguas recebem a resposta padrão de "não entendi".
- Enquete oculta até o voto de teste.

## Fora desta onda

Protocolo de crise, planos e oferta, guildas (parte de código), métrica viral, deploy e backup.
