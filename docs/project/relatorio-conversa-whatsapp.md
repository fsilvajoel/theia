# Relatório: por que a conversa no WhatsApp não está boa

Só diagnóstico: nada foi alterado. Aprove item a item (C1, C2...) e responda às decisões (D1...).

## Resumo

- **O bot só entende pedidos escritos exatamente como estão numa tabela.** "LISTA" funciona; "mostra a lista" não.
- **O que não está na tabela vai para uma IA que só sabe extrair tarefas.** Ela não sabe listar nem ajudar. Ou inventa uma tarefa, ou devolve vazio.
- **Vazio vira a saudação "Oi! Me conta o que você precisa fazer..."**, sempre igual. Por isso parece que ele não leu.
- **Está lento:** as quatro mensagens do print levaram de 8 a 22 s no worker. O "Desfaz", que não usa IA, levou 11 s. A meta é 1 a 2 s.
- A IA que interpreta pedidos já existe no código, mas está desligada em produção.
- **O mínimo que resolve o print:** C1, C2 e C3. O C4 mostra ao usuário como ver o "mais 6".

## O que aconteceu em cada mensagem

| Mensagem | Caminho | Resultado |
|---|---|---|
| "Mostra todos os itens da lista" | Não está na tabela → captura → a IA devolveu uma tarefa | "Anotei: ..." |
| "Me diga seus comandos" | Não está na tabela ("comandos" sozinho está) → captura → a IA devolveu vazio | Saudação |
| "Quero que você liste todas as minhas tarefas" | Igual, já dentro da captura aberta pela anterior | Mesma saudação |

**Onde, no código** (`src/tehia/` omitido):

- Tabela de frases exatas: `modulos/conversa/app/etapa_comando.py:25-99`; comparação em `:170`.
- Sem comando, a mensagem cai no fluxo padrão, `captura`: `modulos/conversa/app/etapas.py`, `EtapaPadrao`.
- A etapa de regras existe, mas nenhuma regra é registrada: `apps/worker/composicao.py:310-370`.
- O prompt não diz que pedido ao bot não é tarefa: `modulos/captura/prompts/extrair_tarefas.md:6-13`.
- Vazio vira a saudação: `modulos/captura/fluxos/captura.py:283-286`. O "oi" usa o mesmo texto: `modulos/conversa/app/etapa_papo.py:59`.

**Confirmado em produção (só leitura):** o log traz `captura.sem_tarefas` nas duas últimas mensagens e não na primeira. `CONVERSA_IA_ATIVA` e `ROTEAMENTO_IA_ATIVO` estão vazias (desligadas). Não há erro de IA registrado no período.

**Por que os testes não pegaram:** o conjunto de conversas passa 80 de 80, mas as consultas testadas são as mesmas frases da tabela.

## Bateria de frases

Rodei 125 frases inventadas no motor real, com banco local e IA falsa que sempre devolve vazio. "Vai à IA" quer dizer que hoje o resultado é tarefa falsa ou texto genérico.

| Grupo | Entende hoje | Exemplos que erram |
|---|---|---|
| Ver a lista | 1 de 27 | "ver lista", "quais são as minhas tarefas?", "mostra o resto", "e os outros 6?" |
| Ajuda | 3 de 16 | "me ajuda", "quais são os comandos?", "como apago uma tarefa?" |
| Concluir | 2 de 11 | "paguei a luz", "marca o pão como feito", "terminei tudo", "pronto" |
| Remover | 2 de 9 | "apaga a tarefa do dentista", "remove a 2", "limpa a lista" |
| Remarcar | 0 de 5 | "muda o dentista pra sexta" (pode virar tarefa duplicada) |
| Pontos, sequência, grupo | 1 de 11 | "meus pontos", "como estou indo?", "meu grupo" |
| Saudação e conversa | 8 de 15 | "valeu demais", "tchau", "quem é você?" |
| Reclamação | 0 de 7 | "não era isso", "você não me respondeu" |
| Pergunta sobre o produto | 0 de 7 | "para de me mandar mensagem", "como mudo meu horário do check-in?" |
| Ambígua | 1 de 7 | "não", "2", "amanhã" |
| Tarefa de verdade | 10 de 10 seguem para a extração, como devem | "mostrar o relatório pro chefe", "listar os convidados da festa" |

Também encontrei:

- **Tarefa falsa sem IA:** logo depois de anotar algo, "e os outros?" cria a tarefa "Os outros?", e "mais tarefas" cria "Tarefas" (`captura.py:117-141`).
- **Laço:** depois de "fiz", responder "não", "nenhuma" ou "ajuda aí" só repete a lista (`etapa_papo.py:90`: só sai com 3 palavras ou mais).

## Correções, por impacto

### C1. Entender "mostra a lista" e "quais os comandos" sem IA
- **Problema:** as três mensagens do print.
- **Causa:** `etapa_comando.py:170` compara a mensagem inteira com a tabela.
- **Correção:** criar `shared/conversa/query_command.py`, no molde de `remove_command.py`, com `parse_query(texto)`, que devolve `"listar"`, `"ajuda"` ou `None`. Usar as expressões do Anexo A, sempre com a frase inteira. Chamar em `EtapaComando.aplicar` quando `nome` ainda for `None`, depois do bloco de remover. Só para quem tem cadastro e nunca para mensagem encaminhada. Manter a tabela atual.
- **Esperado:**
  - "Mostra todos os itens da lista" → "Suas tarefas: 1. ... Para marcar, responda FIZ e o número."
  - "Me diga seus comandos" → texto de ajuda.
  - "Quero que você liste todas as minhas tarefas" → lista.
  - "mostrar o relatório pro chefe" → continua virando tarefa.
- **Testes:** `tests/unit/shared/conversa/test_query_command.py`, com as frases do Anexo B (positivas e negativas). Mais as três frases do print no conjunto, com `no_ai_calls=True`. Mais um caso de encaminhada, que não pode listar.
- **Arquivos:** `query_command.py` (novo), `etapa_comando.py`, o teste novo, `tests/integracao/conversa_conjunto/cases.py`.
- **Esforço:** M. **Modelo:** sonnet. **Risco:** baixo; uma tarefa chamada só "ver a lista" mostraria a lista.

### C2. Nunca responder a saudação a quem fez um pedido
- **Problema:** duas perguntas diferentes receberam a mesma saudação.
- **Causa:** `captura.py:283-286` usa `captura.sem_tarefa` para "não achei tarefa".
- **Correção:** criar o texto `captura.nao_achei` e usá-lo ali quando a mensagem não for encaminhada. A saudação fica só para "oi". Se acontecer duas vezes seguidas, mandar o texto de ajuda. Para isso, guardar `{"sem": 1}` nos dados do estado `aguardando_texto`.
- **Esperado:**
  - 1ª vez → "Não achei uma tarefa nessa mensagem. Para ver as suas, mande LISTA. Para saber o que eu faço, mande AJUDA."
  - 2ª vez seguida → texto de ajuda.
  - "oi" → saudação de hoje.
- **Testes:** 1ª e 2ª resposta diferentes; "oi" igual; tarefa válida depois da 1ª resposta é anotada. Atualizar `test_captura.py:125`, `test_captura_logs.py:37` e os casos do conjunto que esperam `captura.sem_tarefa`. Incluir a chave nova em `CONFUSED` (`harness.py:189`).
- **Arquivos:** `captura.py`, `pt_br.toml`, os testes citados.
- **Esforço:** P. **Modelo:** sonnet. **Risco:** baixo.

### C3. Ensinar à IA de extração que pedido ao bot não é tarefa
- **Problema:** "Mostra todos os itens da lista" virou tarefa. O C1 cobre as frases previstas; este cobre as outras.
- **Causa:** `extrair_tarefas.md:6-13` não tem essa regra nem exemplo de lista vazia.
- **Correção:** acrescentar a regra e os exemplos abaixo, subir a versão para `v3` (no arquivo e em `VERSAO_PROMPT`, `modulos/captura/dominio/pseudonimizar.py`) e atualizar o texto fixo do teste.
  - Regra: "Pedido, pergunta ou reclamação dirigidos à Tehia (ver a lista, saber os comandos, mudar ou apagar algo já anotado) não são tarefas: devolva a lista vazia."
  - Exemplos: "mostra o que eu já anotei" → `{"tarefas": []}`; "mostrar o relatório para o chefe" → uma tarefa.
- **Testes:** `tests/unit/captura/test_prompt_extracao.py`. O efeito real só aparece com o modelo de verdade (C11).
- **Arquivos:** `extrair_tarefas.md`, `pseudonimizar.py`, `test_prompt_extracao.py`.
- **Esforço:** P. **Modelo:** haiku. **Risco:** a IA pode deixar de anotar uma tarefa real; medir com o C11.

### C4. Dizer como ver o "mais 6"
- **Problema:** o check-in mostra 3 tarefas, diz "e mais 6" e não ensina a ver o resto. O comando LISTA só aparece na AJUDA e em algumas respostas.
- **Causa:** `pt_br.toml:273` e `checkin.py:63`. A própria LISTA para em 20 e termina em "E mais N", sem saída (`comandos/fluxos/listar.py:20` e `:62`).
- **Correção:** mudar `checkin.com_tarefas_mais` e subir `_MAX_SHOWN` para 50.
- **Esperado:** "Oi! Chegou o seu check-in do dia. Para hoje: A; B; C e mais 6. Para ver todas, mande LISTA. Se surgir mais alguma coisa, é só mandar."
- **Testes:** `tests/unit/worker/test_checkin.py:402`; lista com 25 tarefas mostra as 25.
- **Arquivos:** `pt_br.toml`, `listar.py`, `test_checkin.py`.
- **Esforço:** P. **Modelo:** haiku. **Risco:** baixo. A LISTA inclui tarefas de outros dias, então pode ter mais itens que o check-in.

### C5. Reduzir a demora
- **Problema:** tempo no worker: 21,7 s, 11,4 s ("Desfaz"), 11,2 s e 8,2 s.
- **Causa provável:** banco distante, com muitas idas em sequência. Contei 10 idas nas mensagens simples e 20 no "Desfaz", fora as da fila. Somam-se:
  - a espera de "digitando", de 1 a 2 s, sempre inteira (`adaptadores/evolution/cliente.py:53-58`);
  - leituras de configuração que travam o worker quando o cache de 45 s vence (`adaptadores/configuracao/adaptador.py:12`);
  - uma gravação do estado do modelo depois da chamada de IA (`adaptadores/openrouter/ia.py:117-118`).
- **Correção, em duas partes:**
  - **C5a, medir:** incluir em `mensagem.processada` o tempo de decisão e o de envio; registrar `ia.respondida` com modelo e tempo; registrar também resposta de IA fora do formato, hoje sem log. Liberar os campos novos em `observabilidade/logs.py`. Nunca logar texto.
  - **C5b, cortar:** descontar da espera de "digitando" o que já passou, com mínimo de 0,5 s; ler a configuração fora do laço principal; juntar identificação, estado e perguntas abertas numa leitura só.
- **Esperado:** LISTA, AJUDA e DESFAZ em até 2 s no worker, se a D2 permitir.
- **Testes:** com 5 s já gastos, a espera é 0,5 s; com 0 s, segue de 1 a 2 s; os campos novos aparecem no log sem texto; o conjunto mostra menos idas ao banco que hoje (média 12,9).
- **Arquivos:** `processador.py`, `processar_entrada.py`, `composicao.py`, `evolution/cliente.py`, `openrouter/ia.py`, `observabilidade/logs.py`, `tests/unit/worker/test_typing_delay.py`.
- **Esforço:** M (C5a é P). **Modelo:** sonnet. **Risco:** médio; o envio rápido demais aumenta a chance de bloqueio do número, daí o mínimo.

### C6. "Para de me mandar mensagem", "apaga tudo", "não era isso"
- **Problema:** pedido de parar, de limpar e reclamação vão para a extração de tarefas. Ignorar um pedido de parar também aumenta o risco de denúncia do número.
- **Causa:** mesma do C1.
- **Correção:** ampliar `parse_query` (Anexo A) e criar dois textos.
- **Esperado:**
  - "para de me mandar mensagem" → o mesmo que PAUSAR.
  - "apaga tudo", "limpa a lista" → não apaga nada: "Para tirar uma tarefa, mande TIRA e o nome dela. Para apagar todos os seus dados, mande APAGAR."
  - "não era isso", "você não entendeu" → "Desculpa, entendi errado. Se anotei algo que não devia, mande DESFAZ. Para ver o que eu faço, mande AJUDA."
  - "meus pontos", "como estou indo?" → PROGRESSO. "meu desafio", "meu grupo" → DESAFIO.
- **Testes:** uma frase por linha acima; "apaga tudo" não remove tarefa nem abre a pergunta do APAGAR; "parar de fumar" e "limpar a casa" seguem como tarefa.
- **Arquivos:** `query_command.py`, `etapa_comando.py`, `pt_br.toml`, `test_query_command.py`.
- **Esforço:** P. **Modelo:** sonnet. **Risco:** baixo. APAGAR continua só com a palavra exata.

### C7. Tarefa falsa em "e os outros?" e laço depois de "fiz"
- **Causa:** `captura.py:117-141` aceita quase tudo depois de "e" ou "mais"; `etapa_papo.py:31-45` não conhece "não" nem "nenhuma".
- **Correção:** em `_appended`, recusar texto terminado em "?" e incluir em `_APPEND_BLOCKERS`: outros, outras, resto, tarefas, itens, lista, comandos. Em `GIVE_UP`, incluir: nao, nenhuma, nenhum, nada, nao quero.
- **Esperado:** "e os outros?" depois de anotar → lista (com o C1). "fiz" e depois "nenhuma" → "Tudo bem, deixei pra lá."
- **Testes:** os dois casos; "e leite" e "mais café" continuam somando; "agora não" no lembrete continua adiando.
- **Arquivos:** `captura.py`, `etapa_papo.py`, `cases.py`.
- **Esforço:** P. **Modelo:** haiku. **Risco:** baixo.

### C8. Texto de AJUDA na ordem certa
- **Problema:** a ajuda começa por "APAGAR: apaga os seus dados", não diz como anotar e não cita "tira o pão".
- **Causa:** `pt_br.toml:102-143`.
- **Correção:** reordenar as quatro versões (`lista`, `lista_com_desafio` e as duas `_jogo_unico`), mantendo em cada uma só os comandos que ela já tem.
- **Esperado:**
  ```
  Para anotar, é só escrever: ligar pro dentista amanhã às 10h.
  LISTA: mostra as suas tarefas.
  FIZ: marca uma tarefa como feita.
  TIRA e o nome: tira uma tarefa da lista.
  DESFAZ: volta a última mudança.
  PROGRESSO: mostra seus dias ativos.
  DESAFIO: mostra o seu desafio e marca o dia.
  PESO: muda o peso de uma tarefa.
  PAUSAR e VOLTAR: param e retomam os lembretes.
  SEM RESUMO: desliga o resumo do fim do dia.
  APAGAR: apaga os seus dados.
  ```
- **Testes:** `test_apagar_ajuda.py`: LISTA vem antes de APAGAR nas quatro versões, e todos os comandos de hoje continuam citados. Conferir `test_challenge_command.py:417`, `test_done_command.py:230` e `test_single_game.py`.
- **Arquivos:** `pt_br.toml`, `test_apagar_ajuda.py`.
- **Esforço:** P. **Modelo:** haiku. **Risco:** baixo.

### C9. Concluir e remover com outras palavras
- **Problema:** "apaga a tarefa do dentista", "remove a 2", "marca o pão como feito" e "paguei a luz" não funcionam.
- **Causa:** `shared/conversa/done_command.py:13-38` e `remove_command.py:11-20`. A palavra "tarefa" é tratada como parte do nome.
- **Correção:**
  - Ignorar "tarefa" e "item" ao comparar nomes.
  - "remove a 2": com lista na tela, tira a 2; sem lista, pergunta qual.
  - Aceitar "marca X como feito", "risca X" e "X feito".
  - Verbo no passado ("paguei a luz") só conclui se o verbo e o nome baterem com **uma única** pendente ("Pagar a luz"). Senão, segue o caminho atual.
  - "terminei tudo" mostra a lista, sem marcar nada.
- **Testes:** cada frase; duas tarefas parecidas perguntam; "comprei o pão" sem tarefa igual não conclui nada; o conjunto segue com zero tarefa errada concluída.
- **Arquivos:** `done_command.py`, `remove_command.py`, `remover.py`, `etapa_comando.py`, `test_remove_and_when.py`, `test_done_command.py`.
- **Esforço:** M. **Modelo:** sonnet. **Risco:** médio, porque conclusão não se desfaz.

### C10. Ser honesto quando pedem para remarcar
- **Problema:** "muda o dentista pra sexta" não tem caminho sem a IA de conversa e pode criar uma segunda tarefa.
- **Causa:** só o interpretador desligado remarca (`apps/worker/interpreter.py:217-237`).
- **Correção:** reconhecer "muda", "adia", "remarca" ou "passa" + nome de uma pendente. Com o interpretador desligado ou sem resposta, avisar em vez de anotar.
- **Esperado:** "Ainda não consigo mudar o horário por aqui. Mande TIRA dentista e depois anote de novo com o novo horário."
- **Testes:** com a pendente, avisa e não cria tarefa; sem pendente com aquele nome, segue como tarefa; com o interpretador ligado, ele responde primeiro.
- **Arquivos:** `shared/conversa/reschedule_command.py` (novo), `etapa_papo.py`, `composicao.py`, `pt_br.toml`.
- **Esforço:** P. **Modelo:** sonnet. **Risco:** baixo. **Dispensável** se a D1 for "ligar para todos".

### C11. Testar com frases livres e com o modelo real
- **Problema:** os testes repetem a tabela, e a IA de teste nunca erra.
- **Correção:** levar as frases do Anexo B ao conjunto. Criar um comando manual, fora do CI, que rode frases inventadas contra o modelo real e mostre acerto e tempo, tanto da extração quanto do interpretador. É a tarefa 4, aberta em `openspec/changes/conversa-inteligente-acoes-e-ia/tasks.md`.
- **Testes:** o comando se recusa a rodar sem a chave e nunca usa dado de usuário.
- **Arquivos:** `cases.py`, `harness.py`, um script novo em `scripts/`.
- **Esforço:** M. **Modelo:** sonnet. **Risco:** custo pequeno de IA por rodada (o desenho estimou US$ 0,10 para 120 turnos).

### C12. Preparar a IA de conversa para poder ligar
- **Problema:** ligada hoje, ela provavelmente estouraria o corte de 3 s. Nas duas últimas mensagens, a decisão inteira, com banco, levou 6,6 s e 4,7 s. Quando ela falha ou responde "nada", a mensagem ainda faz uma segunda chamada, a de extração.
- **Causa:** `etapa_interpretador.py:34` e `:111-112`; o pedido não limita tokens nem o raciocínio do modelo (`openrouter/ia.py:154-163`).
- **Correção:** limitar tokens e desligar o raciocínio, conferindo na documentação da OpenRouter o que cada modelo da cadeia aceita (`require_parameters` está ligado). Separar "nada" de "resposta inválida" em `parse_plan`; com "nada", responder o texto do C2 sem a segunda chamada.
- **Testes:** "nada" faz uma chamada só; inválida ou lenta segue para a extração, como hoje; o corpo do pedido leva os limites.
- **Arquivos:** `openrouter/ia.py`, `interpreter.py`, `etapa_interpretador.py` e seus testes.
- **Esforço:** M. **Modelo:** sonnet. **Risco:** médio; "nada" errado deixa de anotar uma tarefa real.

### C13. Mensagem que ficou sem resposta
- **Problema:** há em produção uma mensagem recebida que nunca foi processada. O worker registra `mensagem.sem_job_vencida` a cada minuto (40 vezes no período que li), e a pessoa não recebe nada.
- **Causa:** `apps/worker/orphan_messages.py:101-118`: acima de 30 minutos, só registra erro, até o apagamento de 24 h.
- **Correção:** registrar uma vez por mensagem e incluir `quantidade` nos campos permitidos do log, onde hoje ela é descartada. Avisar a pessoa depende da D4.
- **Testes:** duas rodadas com a mesma mensagem geram um erro só.
- **Arquivos:** `orphan_messages.py`, `observabilidade/logs.py`, `tests/unit/test_orphan_sweep.py`.
- **Esforço:** P. **Modelo:** haiku. **Risco:** baixo.

## Quando a IA falha, demora ou está desligada

- **Falha ou sem chave:** responde "Estou com dificuldade para entender agora. Mande LISTA...". Está bom.
- **Limite de 20 extrações por dia:** avisa que LISTA e FIZ continuam. Hoje cada "mostra a lista" gasta uma; o C1 resolve.
- **Demora:** até 8 s por modelo, e não começa outro depois de 12 s (`openrouter/cliente.py:6`, `ia.py:22`). Se vier fora do formato, repete tudo uma vez. No pior caso passa de 30 s em silêncio. C5a mede e C12 reduz.

## Ordem e paralelismo

Os arquivos disputados são `pt_br.toml`, `etapa_comando.py`, `captura.py` e `cases.py`. Dentro de uma onda, cada linha é um agente.

| Onda | Em paralelo |
|---|---|
| 1 | **C1** · **C2** · **C3** · **C5a** |
| 2 | **C4 + C8** (mesmo agente, por causa do `pt_br.toml`) · **C7** · **C13** |
| 3 | **C6** (depois do C1 e do C8) · **C5b** |
| 4 | **C9** · **C12** |
| 5 | **C10** · **C11** |

- Na onda 1, C1 e C2 mexem em `cases.py`: C1 só acrescenta casos no fim, e C2 só troca chaves existentes.
- C5a e C13 mexem em `observabilidade/logs.py`; por isso estão em ondas diferentes.
- Mudança de comportamento passa pelo OpenSpec: abrir uma mudança única para este relatório antes da onda 1.
- Identificadores em inglês; comentários e docstrings em português.
- Cada entrega atualiza `docs/project/project-status.md` e passa em `make verificar` e no conjunto de conversas.

## Decisões do Joel

- **D1. Ligar a IA que interpreta?** Recomendo ligar só para o seu número, depois de C1, C5a, C11 e C12. Ela resolve remarcar e as frases que as regras não preveem. O rascunho do termo já descreve o envio das tarefas pendentes, mas segue sem revisão jurídica. Custo estimado no desenho: US$ 0,04 a 0,23 por pessoa ativa por mês.
- **D2. Aproximar o banco do servidor?** Parece ser a maior causa da demora, mas falta medir. Recomendo decidir depois do C5a. Se confirmar, trocar a região ou usar um banco local com backup resolve mais que qualquer ajuste de código.
- **D3. Reduzir a espera de "digitando" quando a resposta já demorou?** Recomendo sim, com mínimo de 0,5 s.
- **D4. Avisar quem ficou sem resposta por falha da fila?** Recomendo uma mensagem única: "Perdi uma mensagem sua. Pode mandar de novo?"
- **D5. "não era isso" deve desfazer sozinho?** Recomendo que não: só sugerir DESFAZ, para não apagar algo certo.

## O que não consegui verificar

- **Conteúdo das respostas da IA.** Sei que devolveu vazio duas vezes; que devolveu tarefa na primeira, deduzo da resposta e do código.
- **Por que a primeira levou 21,7 s.** O log não mede cada etapa. Pode ter sido uma segunda tentativa por resposta fora do formato, que hoje não deixa registro.
- **A distância até o banco.** Deduzi pelo ritmo dos registros; não medi nem consultei o banco.
- **O tempo entre o envio no celular e a chegada ao servidor.** O print só mostra minutos.
- **Versão exata em produção.** O contêiner subiu minutos depois do último commit da `main`; a imagem não traz o número do commit.
- **Acerto do modelo real na bateria.** Não gastei IA paga.
- **De quem é a mensagem sem resposta do C13.** Não consultei.

## Anexo A. Expressões testadas para o C1 e o C6

Aplicar com `fullmatch` sobre `fold(texto).replace("?", "").strip()`. Acertaram todas as frases do Anexo B. "mais" e "?" sozinhos ficam de fora de propósito.

```python
LEAD = r"(?:(?:oi|ola|tehia|por favor|entao|e|agora|ok)[ ,]+)*"
ASK = (
    r"(?:(?:eu )?(?:quero|queria|gostaria)(?: de)?(?: que voce)? "
    r"|(?:voce )?(?:pode|consegue|poderia) |da pra |preciso )?"
)
VERB = (
    r"(?:me )?(?:mostra|mostre|mostrar|lista|liste|listar|ver|veja|exibe|exibir|manda|mande"
    r"|envia|envie|diz|diga|dizer|fala|fale|passa|passe|traz|quais(?: sao)?|qual(?: e)?"
    r"|cade|abre|abrir)(?: (?:pra|para) mim)? "
)
DET = (
    r"(?:(?:todos|todas|tudo|os|as|o|a|meus|minhas|meu|minha|seus|suas|outros|outras"
    r"|esses|essas) )*"
)
OBJ = (
    r"(?:(?:itens|coisas|tarefas|pendencias) (?:da|na|de|pra|para)(?: minha)?"
    r" (?:lista|hoje|amanha|semana)|lista(?: de tarefas| completa| toda| inteira)?"
    r"|tarefas(?: pendentes)?|pendencias|pendentes|agenda)"
)
END = (
    r"(?: (?:de|pra|para) (?:hoje|amanha|fazer)| hoje| amanha| por favor| ai| tehia"
    r"| de novo| completa)*"
)

LIST_PATTERNS = (
    LEAD + ASK + f"(?:{VERB})?" + DET + OBJ + END,
    LEAD + ASK + r"(?:me )?(?:mostra|mostre|mostrar|lista|liste|listar|ver|veja) "
    r"(?:o )?(?:tudo|resto|mais|todas|todos|os outros|as outras|de novo)" + END,
    LEAD + r"(?:quais (?:sao )?)?(?:os outros|as outras|o resto)(?: \d{1,2})?(?: tarefas| itens)?",
    LEAD + r"o que (?:eu )?(?:tenho|tem|falta|preciso|ficou|esta)"
    r"(?: (?:na|da)(?: minha)? lista| pendente| atrasado| (?:pra|para) fazer| fazer| pra| para)*"
    r"(?: hoje| amanha| essa semana)?",
    LEAD + r"(?:tem|tenho) (?:algo|alguma coisa|alguma tarefa|tarefa) "
    r"(?:atrasad[ao]|pendente|(?:pra|para) hoje|hoje)",
)
HELP_PATTERNS = (
    LEAD + ASK + f"(?:{VERB})?" + DET + r"(?:lista de |lista dos )?comandos"
    r"(?: (?:que )?(?:voce )?(?:tem|existem|disponiveis|aceita|entende))?" + END,
    LEAD + r"(?:me ajuda|me ajude|ajuda|preciso de ajuda|quero ajuda|help|menu|opcoes"
    r"|instrucoes)(?: ai| por favor| tehia)*",
    LEAD + r"o que (?:voce|vc|a tehia) (?:faz|sabe fazer|pode fazer|consegue fazer)",
    LEAD + r"o que (?:da|posso|eu posso)(?: pra| para)? fazer(?: aqui| por aqui| com voce)?",
    LEAD + r"como (?:funciona|(?:eu )?(?:uso|usar|te uso)|(?:voce|isso|a tehia) funciona)"
    r"(?: isso| voce| aqui| a tehia)*",
    LEAD + r"quem e voce",
    LEAD + r"(?:voce|vc) e (?:um robo|um bot|uma ia|gente|humana?)",
    LEAD + r"como (?:eu )?(?:marco|concluo|apago|tiro|removo|anoto|crio|mudo|desfaco|adio)"
    r"(?: uma| a| as)? tarefas?(?: como feita)?",
)
# C6
PROGRESS_PATTERNS = (
    LEAD + r"(?:(?:quantos|quais|meus|ver|mostra)(?: os| meus)? )?"
    r"(?:pontos|dias seguidos|dias ativos)(?: (?:eu )?(?:tenho|fiz))?(?: hoje)?",
    LEAD + r"(?:(?:qual|ver|mostra)(?: e)? )?(?:a )?minha (?:sequencia|pontuacao)",
    LEAD + r"como (?:eu )?(?:estou|to) indo",
    LEAD + r"meu progresso",
)
CHALLENGE_PATTERNS = (
    LEAD + r"(?:como (?:esta|ta|vai) |ver |mostra )?(?:o )?meu (?:desafio|grupo)",
    LEAD + r"quem (?:esta|ta) no meu (?:grupo|desafio)",
)
PAUSE_PATTERNS = (
    LEAD + r"(?:para|pare) de (?:me )?(?:mandar|enviar) (?:mensage(?:m|ns)|lembretes?)"
    r"(?: pra mim)?",
    LEAD + r"nao (?:me )?(?:mande|manda|envie) mais (?:nada|mensage(?:m|ns)|lembretes?)",
    LEAD + r"(?:quero )?parar (?:os lembretes|de receber(?: mensage(?:m|ns)| lembretes?)?)",
    LEAD + r"como (?:eu )?(?:paro|pauso|desligo) os (?:lembretes|avisos)",
)
CLEAR_ALL_PATTERNS = (
    LEAD + r"(?:apaga|apague|apagar|limpa|limpe|limpar|exclui|excluir|remove|remover|tira"
    r"|tirar|zera|zerar) (?:tudo|(?:toda )?a lista(?: toda| inteira)?"
    r"|(?:todas )?as (?:minhas )?tarefas|todas|minha lista)",
)
COMPLAINT_PATTERNS = (
    LEAD + r"(?:nao (?:era|foi|e) (?:isso|assim)(?: (?:que )?(?:eu )?(?:pedi|quis|queria|falei))?"
    r"|(?:voce|vc) nao (?:me )?(?:entendeu|respondeu|ajudou)(?: nada)?|(?:ta|esta) errado"
    r"|(?:isso )?nao (?:e|era) (?:uma )?tarefa|nao entendeu(?: nada)?)",
)
```

`CLEAR_ALL_PATTERNS` precisa ser testada antes de `parse_remove`; as outras, depois. `PROGRESS_PATTERNS` e `CHALLENGE_PATTERNS` seguem as chaves de `_CHAVE_DO_COMANDO`.

## Anexo B. Frases para os testes

**Listar:** Mostra todos os itens da lista · Quero que você liste todas as minhas tarefas · mostra minha lista · me mostra as tarefas · ver lista · ver a lista · lista completa · lista tudo · todas as tarefas · minha lista de tarefas · quais são as minhas tarefas? · quais as tarefas de hoje? · o que tem na lista? · o que eu tenho amanhã? · o que falta fazer hoje? · e os outros 6? · quais são os outros? · mostra o resto · ver mais · tem alguma coisa atrasada? · minha agenda · o que tenho pra fazer · o que ficou pendente? · lista por favor · tehia, minhas tarefas

**Ajuda:** Me diga seus comandos · quais são os comandos? · quais comandos você tem? · lista de comandos · ajuda aí · me ajuda · preciso de ajuda · help · o que dá pra fazer aqui? · como eu uso isso? · como marco uma tarefa como feita? · como apago uma tarefa? · quem é você? · você é um robô?

**C6:** meus pontos · quantos dias seguidos? · minha sequência · como estou indo? · meu grupo · como está meu desafio? · como paro os lembretes? · para de me mandar mensagem · apaga tudo · limpa a lista · não era isso · você não me respondeu · isso não é uma tarefa

**Nenhuma regra pode pegar:** mostrar o relatório pro chefe · listar os convidados da festa · ver a lista de material escolar · mandar a lista de compras pra Ana · preciso listar as tarefas da equipe · ajudar minha mãe · pedir ajuda pro Pedro · tirar o lixo · comprar pão amanhã 9h · lista de compras: leite, ovos · mostrar a lista pro João · lista de compras · me ajuda a lembrar de pagar a luz · listar tarefas do projeto X · preciso ver a lista de presença · mandar comandos pro técnico · mostrar tudo pra Ana · ver o resto do filme · arrumar a agenda · comprar agenda · o que tenho que levar na viagem · fazer lista · preciso de ajuda com a mudança · parar de fumar · limpar a casa · apagar as luzes · tirar a lista do mural
