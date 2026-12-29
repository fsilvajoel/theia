# Design

## Context

`openspec/specs/` está vazio. A identidade cria a linha do usuário (canal e telefone) antes do roteador; o fluxo de cadastro só grava `consentiu_em` ao terminar. A ferramenta do canal precisa ter a mensagem no banco dela para entregar o áudio, então não dá para simplesmente desligar essa gravação.

## Goals / Non-Goals

**Goals:** fazer o comportamento bater com o ADR 0011 e com o que a Tehia diz à pessoa, antes dos primeiros convidados.

**Non-Goals:** ver "Fora do escopo" na proposta.

## Decisions

1. **Restrições do OpenRouter fixas no código**, no objeto `provider` de cada requisição (`zdr`, `data_collection`, `require_parameters`), para o modelo principal e a reserva. Sem chave de configuração: não há caso legítimo para desligar com dado real. Nomes dos campos conferidos na documentação do OpenRouter (roteamento de provedores).
2. **404 passa a acionar a reserva.** Com as restrições, pode não haver provedor compatível; a documentação cita 404 para um caso de "nenhum provedor atende". Hoje 404 não tenta a reserva. A reserva vai com as mesmas restrições.
3. **Manter a linha antes do aceite e apagar na recusa**, em vez de não gravar. Não mexe na identidade nem nas etapas do roteador anteriores ao cadastro, e reaproveita o apagamento do APAGAR.
4. **Aceite gravado na hora**, antes de reservar vaga, com a versão do termo. Sem isso, a expiração de cadastro abandonado apagaria quem está na fila da turma.
5. **Apagamento na Evolution direto no banco dela**, por um adaptador atrás de porta. A versão em uso não oferece, até onde se conferiu, uma rota que apague só a cópia; a rota de "apagar para todos" mexe na conversa da pessoa e não serve. Confirmar no ambiente de dev antes (tarefa 3.1).
6. **APAGAR não depende da Evolution estar no ar.** Os dados da aplicação saem primeiro; a falha na cópia vira pendência com nova tentativa. A pendência guarda o mínimo para refazer e some ao concluir.
7. **RLS sem políticas**, ligado por migração em todas as tabelas do schema `public`, incluindo as da fila. O dono das tabelas (usuário da aplicação) não é afetado; os demais papéis não leem nada. Não usar `FORCE ROW LEVEL SECURITY`.

## Aceite versionado e áudio (tarefas 4.1 a 4.3)

- A versão vive em `shared/terms.py` e é a linha "Versão:" do termo (um teste compara). O identificador atual, `2026-12-28`, marca um rascunho; o dono troca quando o texto for revisado (P3).
- WhatsApp grava data e versão no passo do aceite; a web grava no cadastro. O Muse já guardava a versão do próprio aceite.
- Quem aceitou antes continua com a data e versão vazia, sem novo pedido e sem bloqueio. Reaceite segue em aberto (P4); o código não o faz.
- O áudio é barrado em dois pontos: o worker não baixa e o motor responde pedindo texto. A guarda de crise não mudou, mas não recebe áudio de quem não aceitou.
- Aceitar sem terminar o cadastro não conta como conta completa na ligação web–WhatsApp nem no Muse, como antes.

## Risks / Trade-offs

- Sem provedor compatível, a extração de tarefas para. Mitigação: testar principal e reserva antes do beta (tarefa 1.3).
- Se o usuário da aplicação em produção não for dono das tabelas, o RLS derruba o acesso. Conferir antes; rodar migração em produção exige o ok do dono.
- O apagamento na Evolution depende do formato das tabelas dela: fixar a versão e ter teste.
- Números podem aparecer na Evolution em mais de um formato de identificador; conferir (tarefa 3.1).
- Bloquear áudio antes do aceite muda o que chega ao roteador (ver P6). As etapas existentes não são alteradas.

## Migration Plan

Uma revisão Alembic para a versão do termo (e a pendência de apagamento) e outra para o RLS. Usar a próxima numeração livre, conferindo as faixas já reservadas por outras changes. Produção só com o ok do dono.

## Conferência da Evolution (tarefa 3.1)

Feita no ambiente de dev (imagem baseada na 2.3.8), só esquema e formatos agregados.

- `Message`: `key` (JSONB com `id`, `fromMe`, `remoteJid`, `remoteJidAlt`, `participant`, `addressingMode`), `message` (JSONB), `messageTimestamp` (inteiro, segundos), `instanceId`. `MessageUpdate` e `Media` caem em cascata.
- Identificadores: a maioria tem `remoteJid` em `<n>@lid` e o telefone em `remoteJidAlt` (`<n>@s.whatsapp.net`); o restante tem o telefone direto em `remoteJid`. O apagamento precisa casar os dois campos e expandir os apelidos.
- Mensagens enviadas pela Tehia (`fromMe`) também são gravadas, com o destinatário em `remoteJid`: entram no prazo e no APAGAR.
- `IsOnWhatsapp` guarda o número (`remoteJid`, `jidOptions`, `lid`): entra no APAGAR.
- `Contact`, `Chat` e `MessageUpdate` estavam vazias, coerente com a configuração.
- Rota de API para apagar só a cópia: não encontrada (há `deleteMessageForEveryone`, que mexe na conversa).

## Perguntas abertas

- **P1. Texto do consentimento.** Qual o texto final da pergunta no WhatsApp? Há um rascunho em `docs/legal/mensagem-whatsapp.md`. Ele precisa cobrir: tarefas, dado sensível, dados de terceiros, envio ao exterior, 18+ e link do termo.
- **P2. Formato do aceite.** Uma pergunta só (aceite + 18+ + dado sensível) ou passos separados? O rascunho pede a frase "ACEITO, TENHO 18+"; o fluxo atual aceita "1" ou "2".
- **P3. Termo.** Onde publicar (link), quem preenche os campos "[A PREENCHER]" e qual o identificador da primeira versão?
- **P4. Quem já aceitou o texto antigo** precisa aceitar de novo?
- **P5. Prazo da cópia na Evolution.** `docs/etapa8_implementacaoMVP.md` cita 30 dias (decisão 6). Vale 30 ou menos? Como o áudio só precisa dela até o processamento, dá para ser bem menor. Vale também para as mensagens enviadas pela Tehia?
- **P6. Áudio antes do aceite.** Confirma não transcrever e pedir resposta escrita? Qual o texto? Com isso, o áudio de quem não aceitou não chega a nenhuma etapa do roteador.
- **P7. Cadastro abandonado** (nunca respondeu ao pedido): apagar depois de quanto tempo?
- **P8. Recusa.** Qual o texto? Vale citar que um identificador técnico da mensagem dura cerca de 7 dias e que a conversa continua no WhatsApp? E o que responder a quem declara ter menos de 18?
- **P9. Sem provedor compatível** com as restrições: confirma que é melhor a captura falhar do que relaxar? (ADR 0011 indica que sim.)
