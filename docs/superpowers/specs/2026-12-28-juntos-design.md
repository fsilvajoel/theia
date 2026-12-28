# Juntos: um jogo só, centrado no grupo

Desenho aprovado pelo Joel em três ondas. Continua o [Bora junto](2026-12-27-bora-junto-design.md). O app deixa de ser apoio a tarefas e passa a girar em torno de gamificação e grupo.

## Problema

Há dois jogos convivendo. O do WhatsApp (pontos 1/3/5, meta diária, sequência com coringa, guildas, cards dos dias 7 e 21) e o do Bora junto (desafios, dias ativos). No portal, a tela inicial ainda é uma lista de tarefas e o grupo só aparece dentro de cada desafio.

## Regras que não mudam

- Tarefa privada não vale ponto no desafio, vale dia ativo, e nunca é exposta.
- O total do grupo segue a regra de hoje: só com 4 ou mais pessoas; dia ativo privado de hoje entra a partir de amanhã.
- Nada de quem faltou, texto livre entre pessoas, dado de saúde ou crise.

## Onda 1: um jogo só (WhatsApp e Muse)

Flag nova `JOGO_UNICO_ATIVO`, padrão `false`. Desligada, nada muda. Ligada:

- Resposta do "Fiz", comandos de progresso e de meta e o Muse (`ver_progresso`, registrar conclusão, próxima ação) falam de dias ativos e sequência, a mesma conta da web (`shared/dias_ativos.py`), com a mesma comemoração nos marcos.
- Pontos, peso e meta não aparecem. Nos contratos do Muse, os campos de pontos e meta vão nulos e entram os de dias ativos.
- O check-in não pergunta meta.
- Resumo noturno, cards dos dias 7 e 21 e guildas (inclusive `/g/` e `ver_guilda`) se comportam como desligados, mesmo com as flags antigas ligadas.
- Nenhum dado é apagado e os pontos continuam sendo gravados, para que desligar a flag volte ao comportamento anterior.

## Onda 2: tela inicial "Juntos" (portal e API web)

- `GET /desafios` passa a trazer, por desafio: total e meta do grupo (nulos pela regra dos 4), os pontos de quem lê e quem está focando agora (nulo com salas desligadas; só o que a tela do desafio já mostra ao participante).
- A tela inicial se chama "Juntos": cartões com essas informações, marcar e "Bora junto" no próprio cartão.
- A lista de tarefas sai da tela inicial e fica em "Meu espaço", com um atalho.
- O progresso pessoal (dias ativos e sequência) fica na tela inicial até a onda 3.
- Comemoração de marcação no desafio diz o que a pessoa somou ao grupo. Tarefa privada e sessão não prometem soma imediata.
- Sem desafio, a tela explica em poucas linhas como funciona em grupo.
- Fim de desafio tem texto diferente quando a meta foi batida.

## Onda 3: aba "Meu jogo" (depois)

Dias ativos, sequência, marcos e histórico, com rota de histórico na API.

## Fora

"Fiz" do WhatsApp marcar o desafio; guardar tarefas em silêncio (falta definir o gatilho); apagar o código antigo; publicar o portal ou ligar flags em produção.

## Pronto quando

Testes, lint, tipos e fronteiras sem erros; flag desligada reproduz o comportamento atual; nenhuma tela ou resposta expõe tarefa privada; telas conferidas em 320 e 360 px.
