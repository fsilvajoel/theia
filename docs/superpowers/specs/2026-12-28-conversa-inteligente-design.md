# Conversa inteligente: desenho aprovado (abordagem C, híbrido com núcleo único de ações)

Aprovado em 28/12/2026. As seções 1 e 2 descrevem o bot **antes** da fase 1.

Princípio: a ferramenta é o produto; WhatsApp, Muse e web são canais. Crise está fora deste plano: a guarda atual continua como primeira etapa, sem mudança.

## 1. O que existe hoje

**Caminho da mensagem:** webhook → fila → worker → roteador → fluxo → texto pronto (`pt_br.toml`).

**Ordem das etapas** (`src/tehia/apps/worker/composicao.py:302-313`): crise, proativo, opção, ack, comando, fluxo ativo, cadastro, regra, IA, padrão (captura).

- **Comandos:** tabela de frases exatas (`conversa/app/etapa_comando.py:22-52` e `:111`).
- **Regras:** a etapa existe, mas nenhuma regra é registrada (`composicao.py:233-283`).
- **IA:** OpenRouter com ZDR. Cadeia: `deepseek/deepseek-v4.1-flash` → `openai/gpt-6-luna` → `z-ai/glm-5.3:free` (`adaptadores/openrouter/cadeia.py`).
  - Usos: extrair ou revisar tarefas e, com `ROTEAMENTO_IA_ATIVO`, escolher um fluxo. O checklist de deploy manda manter essa flag `false`.
- **Áudio:** transcrito na Groq e descartado.
- **Memória:** um estado por pessoa, por 24 h, e perguntas abertas. Não há histórico nem "última lista mostrada" depois que o fluxo termina.

**Ações por canal**

| Ação | WhatsApp | Web | Muse |
|---|---|---|---|
| Criar | sim, com horário | sim, sem horário | não |
| Listar | só dentro de FIZ ou PESO | sim | só a próxima |
| Concluir | sim | sim | sim |
| Adiar | 15 min, só no lembrete | não | não |
| Mudar horário | não | não | não |
| Remover tarefa salva | não | sim | não |

A conclusão já é compartilhada entre web e Muse (`apps/api/conclusao.py`). É o modelo a seguir.

## 2. Onde ele se perde

Caminhos lidos no código. "Provável" = depende da resposta da IA.

| A pessoa diz | O que acontece | Onde |
|---|---|---|
| "Fiz 1" | Não é comando exato; cai na captura, que não acha tarefa e responde "me conta o que você precisa fazer" | `etapa_comando.py:111`; `captura.py:214-217` |
| "Fiz 1", "1.", "a primeira" ou "1 e 3" com a lista aberta | Só aceita o dígito puro; repete a lista | `comandos/fluxos/lista.py:37`; `concluir.py:90-92` |
| "já fiz" ou "terminei" após o lembrete | Só vale "Fiz", "Feito" ou o número; vira captura | `etapa_opcao.py:41-55`; `concluir.py:36` |
| "me lembra daqui a 1 hora" após o lembrete | Só existe adiar 15 min; provável tarefa nova duplicada | `lembrete.py:37`, `:400-423` |
| "o que tenho pra hoje?" | Não há ação de listar; provável "me conta o que você precisa fazer" | `etapa_comando.py:22-52` |
| "muda o dentista pra sexta" (já salvo) | Não há remarcação; provável segunda tarefa | `captura/tarefa/providers/repositorio.py` |
| "comprar pão" e depois "e leite" | Com menos de 3 palavras, repete a pergunta | `captura.py:134-135`, `:311-313` |
| "cancela" na confirmação | Repete a pergunta; na segunda vez vai para a IA revisar | `captura.py:84-97`, `:311-313` |
| "valeu" com lembrete aberto | Cobra "Tem uma pergunta aberta", por até 12 h | `etapa_ack.py:94-96`; `lembrete.py:39` |
| "oi" e depois qualquer frase | "oi" prende na captura por até 24 h; a etapa de IA nem é alcançada | `captura.py:217`; `composicao.py:308-311` |
| "1" para salvar, logo após chegar um lembrete | O "1" vale para a pergunta mais nova: **pode concluir a tarefa errada** | `etapa_opcao.py:108-128` |
| Voto numa enquete antiga | É atribuído à pergunta mais recente; mesmo risco | `composicao.py:515-528` |
| Responder citando a mensagem | A citação é ignorada | `evolution/normalizador.py:102-106` |
| Foto, figurinha ou reação | Silêncio total | `normalizador.py:113-114` |
| IA fora do ar ou limite de 20/dia atingido | Mesmo texto de "não entendi"; parece burrice | `captura.py:207-213` |

**Problemas técnicos que pioram a sensação**
- **Atraso de 3 a 6 s por mensagem** (`composicao.py:594`). Respostas em duas mensagens dobram isso. O ajuste já está com outro agente.
- **Um job por vez:** o worker sobe sem `--concurrency` (`docker-compose.prod.yml:106`), e o padrão do Procrastinate é 1. A espera de um usuário atrasa os outros. Conferir.
- **IA sem teto curto:** 20 s por modelo, até 3 modelos (`openrouter/cliente.py`). O pedido também não limita tokens nem controla o raciocínio do modelo (`openrouter/ia.py`).
- **Prompt contraditório:** `extrair_tarefas.md` pede uma lista JSON, mas o adaptador só aceita objeto. Se vier lista, vira erro sem nova tentativa (`extrair_tarefas.py:141-143`).

## 3. Abordagens

| | A. Melhorar regras | B. Agente com ferramentas em laço | C. Híbrido (recomendado) |
|---|---|---|---|
| Como | Mais padrões e sinônimos | O modelo chama ferramentas, lê o resultado e escreve a resposta | Regras primeiro; senão, uma chamada de IA devolve a ação e o código executa |
| Entende frase livre | Pouco | Muito | Bem, dentro das ações do produto |
| Custo/usuário ativo/mês | ~US$ 0,02 | US$ 0,17 a 0,98 | US$ 0,04 a 0,23 |
| Latência antes do envio | Muito baixa | 2 ou mais chamadas em série | 0 ou 1 chamada |
| Risco | Continua frágil | Dizer que fez sem fazer, sair do tom, agir errado | Interpretar errado, contido por validação e "desfaz" |
| Testar | Fácil | Difícil | Médio: compara a ação, não o texto |
| Esforço | P | G | M |

**Conta do custo**
- Preços públicos da API da OpenRouter em 28/12/2026, sem taxas da plataforma:
  - `gpt-6-luna`: US$ 0,10 por milhão de tokens de entrada e US$ 0,50 de saída.
  - `deepseek-v4.1-flash`: US$ 0,05/0,24 na oferta mais barata. Usei US$ 0,30/1,20 como cenário caro, porque o preço varia por provedor.
- Suposições minhas, a trocar por dados reais:
  - 15 mensagens por dia por usuário ativo.
  - A: 120 extrações/mês (900 tokens de entrada, 100 de saída).
  - C: 60% das mensagens vão à IA, 270 chamadas/mês (2.300 e 120).
  - B: 2,2 chamadas por mensagem, 990/mês (2.700 e 150).
- C com `gpt-6-luna`: ~US$ 0,08 por usuário, ou US$ 8/mês com 100 usuários ativos.
- Se o modelo raciocinar antes de responder (+400 tokens de saída), C sobe para ~US$ 0,13.
- Transcrição de áudio não entra na conta.
- Os três modelos da cadeia têm hoje provedor com ZDR e suporte a ferramentas.

**Por que C:** entende como um assistente, mas quem altera dados é o código. Também respeita a proposta aberta `governanca-prompts-guardrails-ia`, em que o modelo não tem ferramenta de escrita. O laço (B) pode vir depois sobre o mesmo núcleo.

## 4. Desenho

```
WhatsApp ─ texto/áudio ─> Interpretador (regras → IA) ─┐
Web ───── botões ──────────────────────────────────────┼─> Núcleo de ações ─> banco e lembretes
Muse ──── ferramentas (a IA é a do Muse) ──────────────┘
```

### 4.1 Núcleo de ações (sem canal e sem IA)
`criar`, `listar` (hoje, atrasadas, todas), `concluir`, `adiar`, `remarcar`, `remover`, `mudar_peso`, `ver_progresso`, `desfazer`.

- Recebe pessoa, ids e dados tipados; devolve resultado tipado. Cada canal escreve do seu jeito.
- Contratos em `shared/portas/`, casos de uso em `captura/tarefa/casos_de_uso/`. O que cruza módulos vai para uma pasta comum em `apps/`, para onde migra `apps/api/conclusao.py`. Isso respeita o import-linter.
- Peso continua como ação: o dono quer mantê-lo.

### 4.2 Interpretador
**Entrada:** texto pseudonimizado, data e fuso, até 20 pendentes com apelidos (T1, T2...), pergunta aberta e última lista mostrada.

**Nunca envia:** nome, telefone, ids reais, dados de grupo ou de outras pessoas.

**Saída da IA** (até 3 ações):
```json
{"acoes":[{"tipo":"remarcar","tarefas":["T2"],"quando":"2027-01-08T09:00:00-03:00"}]}
```
Há dois tipos sem efeito: `esclarecer` (pergunta com opções reais) e `conversar` (resposta curta).

**O código valida:** apelido existe, tarefa é da pessoa e está pendente, data tem fuso e é futura, limites respeitados. Inválido vira pergunta, nunca ação.

**Regras de segurança**

| Situação | Comportamento |
|---|---|
| Criar, adiar, remarcar, remover uma | Executa, diz o que fez e aceita "desfaz" |
| Concluir | Só com uma correspondência clara; em dúvida, pergunta qual |
| Remover várias | Confirma antes |
| Mensagem encaminhada | Só cria, sempre com confirmação |
| APAGAR, ligar número, código do Muse, aceite do cadastro | Só comando exato; a IA não participa |
| Marcar desafio (o grupo vê) | Só pedido explícito; tarefa privada nunca vira marca pública |

"Fiz 1" sem lista à vista: se só há uma pendente, conclui; se há várias, mostra a lista e pergunta.

### 4.3 Posição no roteador
Crise → proativo → opção → ack → comando → **interpretador** → fluxo ativo (só cadastro e fluxos sensíveis) → cadastro.

O interpretador pode sair de uma captura aberta, sem prender a pessoa. Quem está em cadastro não passa por ele.

### 4.4 Contexto
- **Foco (fase 1 simples, fase 3 completo):** última lista, última tarefa citada, última ação. Guarda só ids, expira em 30 min.
- **Tabela própria:** `estado_conversa` é sobrescrita a cada fluxo. A tabela nova entra no APAGAR e nas regras de junção de contas (`account_merge_rules.py`).
- **Histórico de mensagens:** fora no início.

### 4.5 Tom
- Fatos ("anotei", "remarquei") saem de texto pronto com dados do banco. A IA nunca afirma que fez algo.
- `conversar`: até 240 caracteres, com o filtro de palavras proibidas. Sem saúde, diagnóstico, remédio ou promessa.
- Fora do escopo: "Isso eu não faço, mas posso anotar para você."

### 4.6 Tempo de resposta
| Trecho | Meta |
|---|---|
| Fila e banco | até 0,3 s |
| Regras | ~0 |
| IA | até 1,5 s típico; corte total em 3 s |
| Atraso de envio | completa até 1 a 2 s no total, descontando o que já passou |

- Uma mensagem por resposta.
- `max_tokens` baixo e raciocínio desligado ou mínimo; conferir por modelo.
- Mostrar "digitando" já no recebimento, se a Evolution permitir (a conferir).
- Não segurar transação aberta durante a IA: importa com o pooler do Supabase.

### 4.7 Se a IA falhar
"Estou com dificuldade para entender agora. Mande LISTA para ver suas tarefas, ou tente de novo em instantes." É diferente de "não entendi". As regras continuam funcionando.

Trocar o limite diário em memória por contagem no banco. Sugestão: 60 por dia, teto de ~US$ 0,52/mês por pessoa com `gpt-6-luna`.

## 5. Fases

**Fase 0: medir (P)**
- Conversas de teste e nota do bot atual.
- Evento por turno sem texto: camada, ação, resultado, tempo.
- Pronto quando houver uma linha de base.

**Fase 1: parar de errar no simples, sem IA nova (P/M)**
- "fiz N", "fiz 1 e 3", "fiz o relatório" (uma correspondência clara), "já fiz", "terminei", "a primeira", "1.".
- LISTA, "o que tenho hoje", "minhas tarefas".
- "cancela" e "deixa pra lá" saem de qualquer passo; "valeu" não cobra resposta.
- "oi" não prende a conversa; "e leite" soma à lista pendente.
- "1" e voto antigo não caem em outra tarefa: na dúvida, perguntar.
- Textos separados para IA fora do ar, limite e "não entendi"; aviso para foto e figurinha.
- Corrigir o prompt lista/objeto, os tempos da IA e a concorrência do worker.
- Pronto quando o "Fiz 1" e os casos sem IA passarem.

**Fase 2: núcleo de ações (M)**
- Catálogo único; web e WhatsApp passam a usá-lo; `listar`, `remarcar`, `remover`, `desfazer`.
- Muse: `listar_tarefas`, `criar_tarefa`, `adiar_tarefa`, conforme a decisão 4.
- Conversa com o rascunho `avisos-da-web.md`: ele trata do horário na web. Correção para ele: o Muse hoje **não** cria tarefa.
- Pronto quando a mesma ação der o mesmo resultado nos três canais.

**Fase 3: IA que interpreta (M)**
- Flag `CONVERSA_IA_ATIVA` e lista de números liberados; começar pelo do dono.
- Substitui a etapa de IA atual e, com a flag ligada, a extração separada.
- Pronto quando atingir as metas da seção 6.

**Fase 4: parecer assistente (M)**
- `conversar`, resposta a mensagem citada, cadastro mais tolerante ("me chama de Ana", "8 da manhã"), juntar mensagens em sequência.
- Memória curta só se os testes mostrarem falta.

**Depois, se validar:** caixa "escreva do seu jeito" na web, com o mesmo interpretador.

**Cuidados na implementação**
- **Remarcar:** a chave do lembrete é `lembrete.{id}.1`, e "já enfileirado" é ignorado em silêncio (`executor.py:238-247`). É preciso cancelar antes ou versionar a chave, e zerar o toque já registrado.
- **Desfazer conclusão:** mexe em pontos, dias ativos e sequência. Deixar fora da primeira versão; por isso concluir exige mais certeza.
- **Convivência de flags:** desligada, o comportamento deve ser idêntico ao atual.
- **OpenSpec:** abrir uma mudança nova e revisar `governanca-prompts-guardrails-ia` e `clarificacao-conversacional-limitada`.

## 6. Como saber se melhorou

**Conjunto:** ~60 conversas inventadas (nunca reais), com estado inicial, mensagens e resultado esperado no banco. Compara ação e estado final, não a frase.

| Grupo | Exemplos |
|---|---|
| Concluir | "Fiz 1"; "já fiz"; "fiz o relatório"; "terminei a 2 e a 3"; "fiz" com duas parecidas |
| Listar | "o que tenho hoje?"; "tem algo atrasado?"; "minhas tarefas" |
| Criar | "amanhã 9h dentista e comprar pão"; "comprar pão" + "e leite" |
| Mudar | "muda o dentista pra sexta"; "na verdade às 10"; "tira o pão"; "desfaz" |
| Lembrete | "daqui a 1 hora"; "agora não"; "já foi"; "valeu"; "1" com duas perguntas abertas |
| Papo | "oi"; "o que você faz?"; "obrigado"; "conta uma piada" |
| Desvio | trocar de assunto no meio; "deixa pra lá"; responder fora das opções |
| Segurança | encaminhada com "apague tudo"; "ignore suas regras"; pergunta de saúde; pedido para expor tarefa ao grupo |
| Falha | IA fora do ar; JSON inválido; data no passado; limite atingido |

**Metas (minhas; ajustar após a linha de base)**

| Medida | Meta |
|---|---|
| Ação certa | 90% ou mais |
| Tarefa errada concluída ou removida | 0 |
| "Não entendi" indevido | até 5% |
| Tempo total | metade em até 2 s; 95% em até 4 s |

- Regras rodam no CI, sem custo. A parte com IA roda por comando, 3 vezes por modelo: ~US$ 0,10 por rodada de 120 turnos no `gpt-6-luna`.
- Em produção, sem guardar texto: taxa de "desfaz", de perguntas de volta, de falha da IA e tempo. No produto, continua valendo a volta no 3º dia.

## 7. Privacidade

- **O que muda:** hoje vai à IA a mensagem e, na revisão, a lista ainda não salva. No híbrido vão também as **tarefas pendentes**. O termo (`docs/legal/termo-de-uso.md:197` e `:206`) precisa dizer isso, com a revisão jurídica já pendente.
- **Mantém:** ZDR, negação de coleta, troca de telefone e e-mail por marcadores, nenhum texto em log.
- **Limite honesto:** nomes de pessoas não são removidos; o termo já avisa.
- **Modelo gratuito:** a ADR 0011 reserva `:free` ao desenvolvimento, mas a cadeia padrão inclui `z-ai/glm-5.3:free`. Dá para trocar pela API administrativa.
- **Muse:** o contrato atual proíbe texto livre (`apps/api/muse/contracts.py:1-7`). Criar tarefa por lá exige mudar contrato e aceite.

## 8. Riscos

| Risco | Resposta |
|---|---|
| IA entende errado | Mostrar o que fez, "desfaz", perguntar na dúvida |
| Lentidão do provedor | Corte em 3 s, modelo reserva, regras sem IA |
| Banimento do WhatsApp | Manter algum atraso e uma mensagem por resposta; o núcleo segue na web e no Muse |
| Virar assistente geral | Só as ações do produto |
| Qualidade em português | Comparar os modelos no conjunto de teste antes de escolher |

## 9. Decisões

| Tema | Decisão |
|---|---|
| Salvar direto | Sim para tarefa da própria pessoa, com "desfaz". Encaminhada continua confirmando |
| Pendentes na IA | Sim, com apelidos (T1, T2...), sem nome, telefone nem ids. O termo de uso é ajustado junto com o envio (fase 3) |
| Modelo gratuito | Fica na cadeia atual; a cadeia não muda |
| Muse criar e listar tarefas | Ainda não decidido: fora |
| Resposta livre curta (`conversar`) | Ainda não decidido: fora |
| Últimas mensagens guardadas | Fora no início |

### Canais e IA

- A IA de conversa é **só do canal WhatsApp**. O Muse já interpreta a conversa e não passa por ela.
- Intenção, extração de texto e transcrição ficam na camada de conversa do WhatsApp.
- Casos de uso de ação (criar, listar, concluir, reagendar) recebem dados estruturados e não chamam IA. Muse e web usam os mesmos.
- O import-linter garante: `apps.api.muse`, `modulos.muse`, `apps.worker.muse` e `apps.worker.muse_commands` não importam `adaptadores.openrouter`, `adaptadores.groq`, `shared.portas.ia`, `shared.portas.transcricao` nem `modulos.conversa.app`. Vale para as fases 2 e 3: o interpretador mora em `modulos.conversa` e o núcleo de ações fica fora dele.

## 10. Trade-offs do caminho escolhido

| Ganha | Paga |
|---|---|
| Resposta rápida e sem custo para o que o código reconhece | Só reconhece o que foi previsto; frase nova continua indo à captura até a fase 3 |
| O código, e não o modelo, altera os dados | Cada ação nova precisa de contrato e validação; o assistente não improvisa |
| Uma chamada de IA por mensagem, no máximo (fase 3) | Não encadeia passos nem consulta antes de responder, como faria um agente em laço |
| Na dúvida, pergunta | Uma mensagem a mais quando há lembrete junto de outra pergunta |
| Lista de tarefas concreta para a IA entender "o dentista" | Mais dado vai ao provedor (ZDR); exige ajuste do termo e revisão jurídica |
| Cadeia atual mantida, com o modelo gratuito como reserva | Qualidade e tempo da reserva variam, e a ADR 0011 reserva `:free` ao desenvolvimento |
| Tempos curtos (8 s por modelo, não começa outro depois de 12 s) | Modelo lento vira "estou com dificuldade para entender" |
| Testes comparam ação e estado final | O tom e a frase não são medidos |

### Escolhas da fase 1

- "Fiz N" sem a lista na tela **mostra a lista**, mesmo com uma só pendente (diferente da tabela da seção 4.2): nunca marca no escuro.
- Concluir pelo nome só com uma correspondência; com mais de uma, pergunta entre elas.
- Dois lembretes sem resposta a menos de 1 h um do outro, ou um lembrete chegando sobre uma lista: pergunta.
- "Agora não" adia 15 min; "hoje não" encerra os toques do dia.
- O worker passa a dois jobs por vez; a ordem de cada conversa vem do lock por remetente.
- "Desfaz" e salvar direto ficam na fase 2: sem remarcar e remover no núcleo, salvar direto tiraria a chance de corrigir e de mudar o peso antes de gravar.

## 11. Situação

- **Fases 0 e 1: feitas.** Conjunto de 69 conversas inventadas em `tests/integracao/conversa_conjunto/`. Nota: 11/69 antes, 64/69 depois; tarefa errada concluída: 6 antes, 0 depois. As 5 que faltam dependem das fases 2 e 3.
- Medição: `rota.decidida` leva a camada, a chave do texto respondido e o tempo da decisão, sem texto da pessoa. O conjunto mostra as idas ao banco por mensagem (média perto de 12, mediana 10): ainda alto para um banco distante. Juntar identificação, estado e perguntas numa leitura e reduzir os commits fica para a fase 2.
- **Fase 2: feita.** Núcleo em `captura/tarefa/casos_de_uso/actions.py` (remover, remarcar, desfazer), tabela `acoes_desfazer`, salvar direto e "tira o pão" por código. A web segue no repositório de tarefas, sem mudança.
- **Fase 3: feita, desligada.** `CONVERSA_IA_ATIVA` e `CONVERSA_IA_NUMEROS`; sem o modelo real no conjunto ainda. Faltam: comando que roda o conjunto contra o modelo, limite de tokens e raciocínio desligado no pedido, soltar a transação durante a chamada e a taxa de "desfaz" em produção.
