# Recursos complementares ao jogo único (aprovado)

Um jogo só, em camadas, sobre o jogo atual. Vale com `JOGO_UNICO_ATIVO=true`.
Regra em uma frase: **fez algo, o dia conta; coisa pesada vale mais para você; com a turma, conta quem apareceu.**

| Camada | Quem vê |
|---|---|
| Dias ativos (número principal) | a pessoa; o grupo vê só a soma, com 4 ou mais |
| Dias seguidos, um só, com coringa e resgate | a pessoa |
| Peso (1, 3, 5) e pontos do dia | **só a pessoa, nunca o grupo** |
| Desafio e turma, contados em **dias** | quem está no grupo |

## Etapa 1

- **Peso** visível e editável: na captura e no comando `PESO` do WhatsApp e na web (ao anotar e depois).
  Tarefa da web nasce com peso 3. Mudar o peso de tarefa já feita não muda os pontos lançados.
- **Pontos do dia**: soma dos pesos concluídos hoje. Sem meta diária.
- **Sequência**: calculada na leitura a partir dos dias ativos e dos dias com tarefa de peso 3 ou mais
  (sem tabela nova). Um coringa por semana, automático; quebrou, uma tarefa de peso 3+ no dia seguinte
  recupera, no máximo uma vez a cada 7 dias. A pessoa é avisada quando um dos dois é usado.
  **Coringa e resgate nunca são vendidos.**
- **Resumo do fim do dia**: sem cartões, **ligado por padrão**, desligável (`SEM RESUMO` ou na Conta).
  Não sai em dia sem nada feito. Depende de `FECHAMENTO_ATIVO=true`.
- **Muse**: mesma sequência. Sem pontos (o aceite do Muse cobre dias ativos e sequência).

## Etapa 2: turma

- Turma é o grupo que continua de um desafio para o outro (a cadeia de rodadas já existente).
  O nome para a pessoa é sempre "turma"; o módulo antigo `guildas` não é usado.
- Ranking acumulado em dias marcados: três primeiros e a própria linha; quem está em zero não aparece.
- Entram no ranking só os participantes da rodada aberta na tela, somando essa rodada e as anteriores.
  Aparece a partir da segunda rodada; no WhatsApp, só a linha da própria pessoa.
- Total do grupo (por rodada) só com 4 ou mais. O ranking não conta tarefa privada.

## Regras que valem para tudo

- Tarefa privada vale dia ativo, nunca ponto em desafio ou turma, e nunca é exposta.
- Nada de humor, diagnóstico ou crise. Nenhum dado existente é apagado.

## Fora do escopo

- **Meta diária**: etapa seguinte, em [desenho próprio](2026-12-28-meta-diaria-design.md).
- Ranking entre turmas e itens pagos.
