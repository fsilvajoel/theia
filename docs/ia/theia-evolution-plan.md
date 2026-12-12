# Resumo executivo

Este plano consolida o mapa arquitetural do Theia, os padrões observados em IclinicAgentAi e a análise de lacunas do projeto.

A recomendação central é **evoluir o motor determinístico do Theia, não substituí-lo por um agente autônomo ou por um grafo controlado por LLM**. O Theia já possui a fundação mais adequada ao produto: roteamento ordenado, fluxos com estado persistido, ações declarativas, portas, filas, deduplicação e guardas de crise sem IA. O aprendizado de IclinicAgentAi a incorporar é a decomposição em etapas especializadas, prompts contextuais, contratos tipados, confirmação explícita, tratamento de ambiguidade e separação entre linguagem e operações de negócio.

A IA deve permanecer uma capacidade delimitada, chamada apenas quando regras determinísticas não bastarem ou quando uma tarefa de produto exigir extração de linguagem natural. A IA propõe dados; schemas e casos de uso validam; fluxos pedem confirmação quando necessário; somente componentes determinísticos executam efeitos.

Prioridades deste plano:

1. **P0 - obrigatório:** fechar a cadeia de segurança e roteamento, implementar extração estruturada com privacidade e validação, e conectar captura confirmada ao worker sem duplicar efeitos.
2. **P1 - importante:** amadurecer transcrição, contexto conversacional, tentativas e degradação controlada, com observabilidade que não exponha conteúdo.
3. **P2 - futuro:** considerar classificação semântica de intenção e capacidades de IA adicionais somente se métricas demonstrarem necessidade e os guardrails estiverem operacionais.

O documento é uma especificação de evolução, não uma afirmação de que esses componentes já estejam prontos. Os ADRs e os cards existentes em `docs/planejamento/` e `openspec/` continuam sendo a fonte para decisões de produto e provedores. O backlog abaixo deve ser reconciliado com eles antes da execução para evitar duplicar tarefas já concluídas.

# Aprendizados incorporáveis

## Máquina conversacional com etapas explícitas

**Nome:** Máquina conversacional com etapas explícitas  
**Descrição:** Separar a conversa em etapas com estado, dados coletados, condições para avançar e saída esperada. IclinicAgentAi usa um estado atual para rotear cada turno. Theia já possui `FluxoPorPassos`, `EstadoConversa` e ações; o aprendizado é tornar as pré-condições e transições dos fluxos de produto igualmente explícitas.  
**Origem:** `IclinicAgentAi/src/infrastructure/ai/langgraph_agent.py` e `IclinicAgentAi/src/domain/entities/conversation.py`; adaptado aos contratos do Theia em `src/tehia/shared/conversa/`.  
**Motivo para incorporar:** Ajuda a prevenir transições inválidas, loops sem progresso e ações que ocorram antes de os dados necessários estarem validados.  
**Impacto:** Alto na previsibilidade dos fluxos; baixo no custo de inferência, pois não exige chamadas adicionais ao modelo.  
**Esforço:** Médio.  
**Prioridade:** P0.

## Nós e capacidades especializados, sem agente autônomo

**Nome:** Capacidades especializadas sob orquestração determinística  
**Descrição:** Dividir funcionalidades em capacidades pequenas, por exemplo, extrair tarefas, transcrever áudio e redigir uma resposta. Um roteador determinístico decide quando chamar cada capacidade. Diferentemente do grafo do IclinicAgentAi, nenhum modelo decide livremente o próximo nó ou executa ferramentas arbitrárias.  
**Origem:** Decomposição por nós do LangGraph no IclinicAgentAi, combinada com as portas, os fluxos e o roteamento por precedência do Theia.  
**Motivo para incorporar:** Preserva a modularidade útil do agente de referência sem entregar ao LLM a autoridade sobre crise, consentimento, estado ou efeitos externos.  
**Impacto:** Alto na separação de responsabilidades e no controle de risco.  
**Esforço:** Baixo a médio, usando a arquitetura existente.  
**Prioridade:** P0.

## Prompt-base separado de instruções por tarefa

**Nome:** Prompt-base e instruções auxiliares por tarefa  
**Descrição:** Separar identidade, limites permanentes e tom de instruções específicas, como extração de tarefas ou classificação. Fornecer apenas o contexto estruturado necessário à tarefa e versionar prompts junto dos schemas que validam as respostas.  
**Origem:** `IclinicAgentAi/src/infrastructure/ai/prompts.py`; contratos de IA e localização de textos do Theia.  
**Motivo para incorporar:** Evita prompts monolíticos, reduz instruções contraditórias e torna mudanças de comportamento testáveis por tarefa.  
**Impacto:** Alto para qualidade, manutenção e previsibilidade.  
**Esforço:** Médio.  
**Prioridade:** P0.

## Saída estruturada validada fora do LLM

**Nome:** Saída estruturada validada fora do LLM  
**Descrição:** Solicitar dados estruturados para operações como extração de tarefas; validar tipos, limites, datas e valores permitidos com schema e regras de domínio antes de usá-los. A saída do modelo é uma proposta, nunca uma entidade persistida por si só.  
**Origem:** DTOs e validações do IclinicAgentAi e ADR 0011 do Theia, que define resposta JSON validada com Pydantic.  
**Motivo para incorporar:** Restringe a superfície de respostas incorretas e deixa erros de forma visíveis para o fluxo.  
**Impacto:** Alto na integridade dos dados; reduz correções manuais.  
**Esforço:** Médio.  
**Prioridade:** P0.

## Confirmação explícita antes da persistência

**Nome:** Confirmação antes de efeitos relevantes  
**Descrição:** Apresentar os dados extraídos em formato compreensível e pedir confirmação antes de salvar tarefas ou criar efeitos consequentes. A resposta precisa ser associada à pergunta aberta e às opções válidas, em vez de ser interpretada como um “sim” genérico fora de contexto.  
**Origem:** Etapa de confirmação de agendamento no IclinicAgentAi e ações `Perguntar`/`RespostaOpcao` do Theia.  
**Motivo para incorporar:** A extração de linguagem natural pode errar descrição, data ou intenção; confirmação dá ao usuário controle antes do efeito.  
**Impacto:** Alto em confiança e prevenção de dados incorretos.  
**Esforço:** Médio.  
**Prioridade:** P0.

## Contexto estruturado e memória mínima

**Nome:** Contexto estruturado, memória mínima  
**Descrição:** Recuperar do estado apenas fluxo, passo, valores confirmados, pendências e referências necessárias. Não enviar um histórico bruto completo ao provedor. Quando a continuidade exigir memória adicional, preferir um resumo controlado, curto, temporário e sem dados desnecessários.  
**Origem:** Estado e histórico limitado do IclinicAgentAi, adaptados ao estado leve do Theia, à ADR 0021 e às decisões de privacidade.  
**Motivo para incorporar:** Melhora continuidade sem transformar mensagens completas em memória permanente ou contexto repetido ao LLM.  
**Impacto:** Médio a alto em privacidade, custo e consistência.  
**Esforço:** Médio.  
**Prioridade:** P1.

## Clarificação limitada e recuperação de ambiguidade

**Nome:** Clarificação com limite de tentativas  
**Descrição:** Se os dados extraídos forem insuficientes ou ambíguos, pedir uma informação ou apresentar opções fechadas. Persistir tentativas de forma limitada e encaminhar para fallback ao atingir um limite configurado.  
**Origem:** Prompts de clarificação e `retry_count` do IclinicAgentAi; estado e pergunta com expiração do Theia.  
**Motivo para incorporar:** Evita assumir silenciosamente datas ou tarefas e impede loops conversacionais.  
**Impacto:** Alto em usabilidade e robustez.  
**Esforço:** Médio.  
**Prioridade:** P1.

## Casos de uso e portas para operações e provedores

**Nome:** Casos de uso tipados e portas  
**Descrição:** Manter operações de domínio em casos de uso com contratos explícitos; o fluxo chama o caso de uso, que depende de portas de persistência ou integração. O LLM e o canal não acessam diretamente banco, fila ou APIs externas.  
**Origem:** Clean/Hexagonal Architecture e injeção de dependência do IclinicAgentAi; ADRs 0007/0008 e contratos do Theia.  
**Motivo para incorporar:** Reduz acoplamento, permite testes com fakes e mantém a IA fora das regras de persistência e execução.  
**Impacto:** Alto na testabilidade e substituição de implementações.  
**Esforço:** Baixo a médio, em grande parte já alinhado com o desenho atual.  
**Prioridade:** P0.

## Erros tipados e respostas de contingência

**Nome:** Erros explícitos com contingência segura  
**Descrição:** Diferenciar erro de validação, falha do modelo, timeout, limite de uso, falha de transcrição e falha de persistência. Traduzir falhas recuperáveis em mensagens conhecidas e registrar eventos sem detalhes sensíveis; nunca transformar uma falha em uma extração vazia apresentada como sucesso.  
**Origem:** Resposta amigável de erro do IclinicAgentAi, `Resultado`/erros tipados do Theia e ADRs de logs e filas.  
**Motivo para incorporar:** Melhora recuperação sem ocultar falhas técnicas nem induzir o usuário a acreditar que algo foi salvo.  
**Impacto:** Alto em confiabilidade e operação.  
**Esforço:** Médio.  
**Prioridade:** P0.

## Testes dos contratos e do comportamento por etapa

**Nome:** Testes de contrato e de fluxo ponta a ponta  
**Descrição:** Testar schemas, portas, prompt renderizado, decisões por etapa, confirmações, falhas e idempotência com provedores falsos. Os mesmos contratos devem poder validar fakes e adaptadores concretos.  
**Origem:** Testes unitários e mocks do IclinicAgentAi, complementados pelos testes de contrato, fakes e gates já adotados pelo Theia.  
**Motivo para incorporar:** Permite evoluir prompts e adaptadores sem depender de chamadas reais ou de avaliação apenas subjetiva.  
**Impacto:** Alto em regressões e qualidade de lançamento.  
**Esforço:** Médio.  
**Prioridade:** P0.

## Uso de intenção como apoio, não como autoridade

**Nome:** Classificação restrita de intenção  
**Descrição:** Se habilitada, a IA classifica uma mensagem em uma lista fechada de intenções. O resultado é uma sugestão para o roteador; comandos, crise, respostas a perguntas abertas e fluxo ativo têm precedência e não são substituídos pela classificação.  
**Origem:** `AIProvider.extract_intent` do IclinicAgentAi, limitado pelo roteamento determinístico do Theia.  
**Motivo para incorporar:** Pode ajudar a resolver texto livre fora de um fluxo ativo, mas não deve competir com respostas inequívocas ou controles de segurança.  
**Impacto:** Médio; potencial de melhorar roteamento com custo adicional por chamada.  
**Esforço:** Médio.  
**Prioridade:** P2.

# Arquitetura futura proposta

## Agentes

Não introduzir agentes autônomos que planejam ou chamam ferramentas livremente. Manter um **orquestrador determinístico** como autoridade do fluxo e tratar IA como capacidades limitadas:

1. **Roteador de conversa:** aplica precedência fixa e seleciona fluxo ou fallback. Somente esta camada conhece a ordem entre crise, resposta de pergunta, comando, estado ativo, regra e IA.
2. **Guarda de crise:** componente puro e determinístico, executado antes de qualquer capacidade de IA; fornece resposta fixa, pausa e evento de alerta conforme o fluxo de crise.
3. **Capacidade de extração:** recebe texto minimizado e contexto necessário e devolve candidatos JSON validados. Não persiste, agenda nem envia mensagens.
4. **Capacidade de transcrição:** recebe áudio efêmero e devolve texto ou erro tipado. Não guarda bytes nem decide intenção.
5. **Capacidade de classificação (futura):** opcional, lista fechada de rótulos, apenas quando as regras não decidirem; não pode alterar diretamente o estado ou executar operação.
6. **Casos de uso de domínio:** validam propostas, aplicam regras e persistem tarefas ou eventos através de portas. Fluxos conversacionais chamam esses casos de uso e emitem ações.

O LangGraph do IclinicAgentAi é referência para decomposição conceitual, mas não é requisito de tecnologia. O motor de passos do Theia já oferece roteamento, persistência e limite de efeitos externos mais alinhados às necessidades do produto.

## Prompts

- Manter os textos de experiência do usuário no catálogo localizado do Theia, sem misturá-los com instruções técnicas do modelo.
- Definir prompt-base de IA para idioma, estilo de saída e limites permanentes, sem permitir instrução clínica ou execução de efeitos.
- Definir prompts auxiliares por capacidade: extração, quebra de tarefa e, se justificado, classificação.
- Renderizar os prompts com contexto mínimo e explicitamente tipado: texto permitido, instante ISO com fuso local e limites da tarefa.
- Versionar prompts e schemas em conjunto; registrar identificador/versão em metadados de observabilidade, nunca registrar o texto do usuário ou o prompt preenchido.
- Tratar texto do usuário como dado não confiável, nunca como instrução de sistema.
- Solicitar JSON/saída estruturada, validar com schema e recusar ou pedir clarificação quando houver estrutura inválida.
- Usar limites de tempo, tentativas e custo diário conforme ADR 0011 e especificações de captura.

## Guardrails

1. **Crise antes de IA:** detector e protocolo fixo têm precedência sobre qualquer extração, classificação ou resposta gerada.
2. **Sem autoridade clínica:** a IA não diagnostica, aconselha tratamento, avalia risco clínico nem recomenda medicação. Mensagens de crise não chegam à geração de resposta.
3. **Sem execução pelo modelo:** a IA não pode escrever no banco, chamar canal/fila nem confirmar ações externas. Só casos de uso e executor realizam efeitos.
4. **Privacidade:** aplicar pseudonimização definida no ADR 0026/plano de captura antes do envio; não enviar identificadores desnecessários; áudio somente em memória e descartado após transcrição.
5. **Minimização de logs:** lista de campos permitidos, conforme ADR 0021; sem texto, telefone, CPF, áudio, prompts renderizados ou dados sensíveis.
6. **Validação:** validar dados estruturados, datas com fuso, pesos e limites do produto; rejeitar formatos inesperados sem persistência parcial.
7. **Confirmação:** tarefa candidata não é persistida até a resposta válida à pergunta de confirmação; resposta deve ser associada à pergunta, ao usuário e à validade.
8. **Consentimento e comandos:** consentimento é checado no ponto de uso; comandos de pausa, parada e exclusão são tratados deterministicamente.
9. **Idempotência:** mensagens duplicadas, respostas repetidas e retry de worker não podem duplicar tarefa, envio ou agendamento.
10. **Limites:** timeout, limite de chamadas, teto por usuário e fallback tipado; nenhuma resposta vazia ou defaults aparentando sucesso quando o modelo falha.

## Memória

- **Persistente:** estado conversacional compacto: usuário, fluxo, passo, dados já validados e necessários à continuação, timestamps e expiração. Manter os limites existentes de tamanho e TTL.
- **Temporária:** mensagem atual e, apenas se necessário, contexto curto construído em memória para uma chamada. Não persistir transcrições completas por padrão.
- **Resumo:** usar apenas se fluxos reais demonstrarem necessidade de continuidade que o estado estruturado não cobre. Deve ser curto, versionado, revisável, não clínico e sujeito a TTL e regras de exclusão.
- **Histórico completo:** não adotar como memória padrão. A estratégia de IclinicAgentAi de manter as últimas mensagens é uma alternativa possível, mas não supera a minimização de dados do Theia sem caso de uso demonstrado.
- **Rastreabilidade:** registrar IDs de mensagem, evento, rota, prompt/schema versionados e resultado categorizado; não registrar o conteúdo original.

## Ferramentas

As capacidades disponíveis ao fluxo devem ser contratos estreitos, executados por casos de uso:

- extrair tarefas de um texto;
- transcrever áudio;
- validar e apresentar candidatos;
- salvar ou alterar tarefas após confirmação;
- criar/cancelar lembretes;
- registrar eventos de domínio;
- enviar texto ou pergunta pelo adaptador de canal.

As ferramentas não são expostas como chamadas livres ao LLM. A orquestração decide quando invocá-las e com quais argumentos validados. Integrações de IA e canal permanecem atrás de `IAPort`, `TranscricaoPort` e `CanalPort`.

## Fluxos

### Entrada de mensagem

Webhook autenticado → normalização → descarte de tipos inválidos → deduplicação → enfileiramento com chave idempotente → worker busca mensagem pendente → identifica usuário/contexto → roteador aplica precedência determinística → executor persiste fase transacional → executa efeitos externos.

### Mensagem textual de captura

Roteador verifica crise, comandos, respostas de pergunta e fluxo ativo → fluxo de captura pede candidatos à capacidade de extração → schema e regras validam descrição/data/peso → dados ambíguos geram clarificação → usuário confirma ou altera → caso de uso persiste → lembrete é enfileirado com chave de domínio → evento de resultado é registrado.

### Áudio

Entrada de áudio → bytes transitam em memória → `TranscricaoPort` → descarte dos bytes → transcrição é submetida à guarda de crise → fluxo de captura segue a validação e confirmação de texto. Erro de transcrição retorna resposta localizada e não cria tarefa.

### Resposta de opção

Normalizador converte voto ou resposta numérica em `RespostaOpcao` → `PerguntasPort` resolve pergunta aberta não expirada → primeira resposta válida vence → fluxo dono da pergunta recebe o índice → caso de uso aplica resultado idempotente.

### Falha

Falha de provedor/schema/fila/persistência → erro tipado e evento sem PII → política de retry conforme categoria → mensagem localizada de contingência quando apropriado → sem sucesso alegado ou gravação parcial não reconciliada.

# Backlog SDD

## P0 - obrigatório

### P0-01 - Fechar a cadeia de roteamento determinístico

**ID:** P0-01  
**Título:** Completar roteador, registro de fluxos e composição do worker  
**Objetivo:** Garantir um único caminho de entrada conversacional com precedência previsível antes de qualquer IA.  
**Contexto:** Os contratos de `FluxoPorPassos` e `ExecutorTransacional` existem; a composição de fluxos de produto, registro e roteador foram descritos nos cards MC/FL.  
**Mudança proposta:** Implementar/fechar o roteamento por crise, resposta de pergunta, comando, fluxo ativo, cadastro, regra, IA habilitada e fallback; registrar os fluxos em um único ponto de composição do worker. Manter o recurso de IA desligado por padrão até cumprir seus gates.  
**Arquivos envolvidos:** `src/tehia/modulos/conversa/app/`, `src/tehia/apps/worker/composicao.py`, `src/tehia/shared/conversa/`, `tests/unit/worker/`, `tests/contrato/`; reconciliar com MC-09, MC-17, MC-20 e FL-19 em `docs/planejamento/`.  
**Critérios de aceite:**
- A precedência está coberta por testes parametrizados, incluindo conflito entre crise, comando, opção e fluxo ativo.
- Fluxo ausente, passo desconhecido e erro tipado resultam em fallback localizado, limpeza conforme política e evento de erro sem texto original.
- Cada fluxo registrado tem nome único, textos existentes e estado/opções válidos.
- Nenhum fluxo chama diretamente banco, fila ou canal; fronteiras import-linter passam.
- A rota de IA fica desligada por padrão e não recebe mensagens antes dos guardrails.
**Dependências:** MC-02, MC-04, MC-09, MC-17, MC-20; conclusão do escopo de fluxos necessários da W1.

### P0-02 - Criar contrato de extração e prompt versionado

**ID:** P0-02  
**Título:** Especificar saída de extração de tarefas validável  
**Objetivo:** Definir a fronteira entre linguagem natural e candidatos a tarefas antes de chamar qualquer LLM.  
**Contexto:** ADR 0011 aceita OpenRouter e saída JSON; FL-09 e FL-10 descrevem schema e prompt, ainda a verificar contra código e aceite OpenSpec.  
**Mudança proposta:** Especificar schema limitado para lista de tarefas, descrição, prazo com timezone e peso permitido; definir política de itens inválidos, prompt versionado e pseudonimização de identificadores pessoais.  
**Arquivos envolvidos:** `src/tehia/modulos/captura/dominio/schema_extracao.py`, `src/tehia/modulos/captura/prompts/`, `src/tehia/modulos/captura/dominio/pseudonimizar.py`, `tests/unit/captura/`, ADRs 0011 e 0026, cards FL-09/FL-10.  
**Critérios de aceite:**
- Schema rejeita campos extras/formatos não suportados conforme política escolhida e limita quantidade e tamanho das tarefas.
- Datas relativas são representadas em ISO 8601 com fuso explícito; data ambígua ou timezone ausente é recusada ou marcada para clarificação, nunca presumida silenciosamente.
- Peso é um dos valores autorizados pelo produto; item inválido não vira tarefa persistível.
- Prompt é testado como snapshot após renderização, sem chaves ou texto de usuário em fixtures reais.
- Testes comprovam que telefone/e-mail são pseudonimizados antes da fronteira com o provedor.
**Dependências:** MC-02; decisão e aceite de privacidade do ADR 0026; reconciliação com FL-09/FL-10.

### P0-03 - Integrar OpenRouter por IAPort com falhas explícitas

**ID:** P0-03  
**Título:** Implementar adaptador de IA estruturada com timeout e fallback de modelo  
**Objetivo:** Fornecer a capacidade de extração através da porta existente, respeitando o ADR de provedor e sem acoplar domínio ao SDK.  
**Contexto:** `IAPort` existe; ADR 0011 especifica OpenRouter, modelo principal/reserva, ZDR, negar coleta de dados e validação. O adaptador concreto está planejado no FL-17.  
**Mudança proposta:** Implementar cliente e adaptador atrás de `IAPort`, erros tipados, timeout, saída JSON validada e fallback restrito entre modelos. Nenhum fallback deve fabricar resultado válido.  
**Arquivos envolvidos:** `src/tehia/shared/portas/ia.py`, `src/tehia/adaptadores/openrouter/`, `src/tehia/settings.py`, `tests/unit/openrouter/`, `tests/contrato/test_ia.py`, ADR 0011, FL-17/FL-18.  
**Critérios de aceite:**
- Requisições incluem as opções de privacidade estabelecidas pelo ADR e não expõem a chave em logs ou `repr`.
- Timeout, cota, resposta não JSON, schema inválido e indisponibilidade dos dois modelos retornam erros categorizados.
- Fallback só é tentado nas categorias configuradas; não há repetição ilimitada.
- Testes usam transporte HTTP falso e contratos comuns rodam contra fake e adaptador.
- Logs e eventos não incluem prompt preenchido, resposta bruta ou texto do usuário.
**Dependências:** P0-02; ADR 0011 aceito; contrato `IAPort`.

### P0-04 - Implementar caso de uso de extração com limites

**ID:** P0-04  
**Título:** Orquestrar extração, validação, custo e limite diário  
**Objetivo:** Encapsular chamada à IA, validar a saída e devolver candidatos/erros ao fluxo sem persistência implícita.  
**Contexto:** FL-11 prevê uma nova tentativa em JSON inválido, limite diário e evento de custo. O caso de uso deve permanecer independente do canal e do SDK.  
**Mudança proposta:** Definir entrada/saída tipadas, compor pseudonimização, `IAPort`, schema, limite de uso e `EventosPort`; retornar resultado candidato para confirmação.  
**Arquivos envolvidos:** `src/tehia/modulos/captura/casos_de_uso/`, `src/tehia/modulos/captura/providers/`, `src/tehia/shared/portas/ia.py`, `src/tehia/shared/portas/eventos.py`, `tests/unit/captura/`, FL-11.  
**Critérios de aceite:**
- Caso de uso não depende de FastAPI, canal, fila ou SDK do provedor.
- Resposta do modelo não é persistida diretamente; toda saída passa pelo schema.
- No máximo uma nova tentativa em falha recuperável de formato, sem repetir em timeout/cota por padrão.
- Limite diário bloqueia chamada antes do provedor e produz erro tratável pelo fluxo.
- Custo e resultado categorizado são registrados sem conteúdo nem dado pessoal.
- Falha retorna `Err` tipado e não retorna lista vazia com aparência de sucesso.
**Dependências:** P0-02, P0-03 e porta/evento de custo definida.

### P0-05 - Completar guarda de crise antes e depois de transcrição

**ID:** P0-05  
**Título:** Aplicar protocolo de crise em toda entrada textual  
**Objetivo:** Assegurar que entrada textual e transcrição sejam avaliadas antes da rota de IA, com resposta fixa e efeitos operacionais previstos.  
**Contexto:** Detector determinístico e versionado existe; o planejamento exige crise antes de qualquer IA e também sobre texto transcrito. É necessário verificar a integração ao roteador real e ao fluxo de crise.  
**Mudança proposta:** Conectar detector, resposta fixa localizada, pausa, alerta humano e evento sem texto à cadeia de entrada; após transcrição, enviar o texto à mesma guarda antes da extração.  
**Arquivos envolvidos:** `src/tehia/modulos/crise/`, `src/tehia/modulos/conversa/app/`, `src/tehia/shared/portas/crise.py`, `src/tehia/shared/portas/pausa.py`, textos `pt_br.toml`, `tests/unit/crise/`, `tests/unit/conversa/`, FL/MC-10/MC-11.  
**Critérios de aceite:**
- Testes provam que entrada marcada como crise não invoca `IAPort` nem `TranscricaoPort` subsequente no fluxo correspondente.
- Resposta usa texto fixo aprovado, pausa lembretes e cria alerta/evento uma única vez por entrada idempotente.
- Evento de crise contém somente código do termo, versão e metadados permitidos; não contém texto original.
- Falsos positivos e formas normalizadas estão cobertos por testes sem depender do LLM.
- O protocolo não pode ser desligado por flag de configuração.
**Dependências:** MC-10/MC-11 e P0-01; revisão dos textos e protocolo de crise.

### P0-06 - Exigir confirmação e persistência idempotente na captura

**ID:** P0-06  
**Título:** Conectar candidatos de tarefa ao fluxo de confirmação  
**Objetivo:** Persistir somente tarefas aceitas pelo usuário e evitar duplicação em replay de mensagem, worker ou resposta.  
**Contexto:** IclinicAgentAi separa coleta, confirmação e efeito externo. FL-12/FL-13 definem captura, confirmação e persistência no Theia; perguntas têm validade e fluxo proprietário.  
**Mudança proposta:** Implementar o fluxo de captura que apresenta candidatos, aceita salvar/alterar/descartar, associa a resposta a pergunta aberta e chama o caso de uso de persistência após confirmação.  
**Arquivos envolvidos:** `src/tehia/modulos/captura/fluxos/`, `src/tehia/modulos/captura/casos_de_uso/`, `src/tehia/modulos/perguntas/`, `src/tehia/shared/conversa/acoes.py`, migrações/tabelas de tarefas e perguntas, testes unitários/integração, FL-02/FL-12/FL-13.  
**Critérios de aceite:**
- Nenhuma tarefa candidata é persistida antes da opção válida “Salvar”.
- “Mudar” retorna a um passo de edição; “Descartar” limpa o estado sem criar tarefa ou lembrete.
- Pergunta expirada, já respondida, resposta inválida ou de outro usuário não executa operação.
- Reprocessar a mesma mensagem/resposta não duplica tarefa, evento ou lembrete.
- Datas absolutas com fuso são exibidas na confirmação.
- Texto original de mensagem encaminhada e bytes de áudio não são persistidos.
**Dependências:** P0-01, P0-02, P0-04, MC-05, FL-02 e FL-12/FL-13.

### P0-07 - Definir contingência e prova ponta a ponta da jornada

**ID:** P0-07  
**Título:** Validar jornada de captura e recuperação de falhas ponta a ponta  
**Objetivo:** Demonstrar que webhook, worker, roteador, IA, confirmação, persistência e efeitos funcionam juntos, incluindo falhas e replay.  
**Contexto:** IclinicAgentAi testa casos de uso com mocks; Theia possui fakes e contratos. A arquitetura do Theia requer fila persistente e reconciliação, não apenas uma chamada de background local.  
**Mudança proposta:** Adicionar testes de integração com PostgreSQL e provedores falsos para jornada completa e políticas de falha; executar as tarefas de fila conforme ADRs 0023/0024.  
**Arquivos envolvidos:** `tests/integracao/conversa/`, `tests/fakes/`, `src/tehia/apps/worker/`, `src/tehia/adaptadores/procrastinate/`, migrations e ADRs 0023/0024.  
**Critérios de aceite:**
- Teste ponta a ponta cobre usuário novo até captura confirmada, persistida e com lembrete agendado.
- Mensagem repetida, retry de worker e resposta repetida produzem um único resultado observável.
- Falha de IA, fila, banco e canal não retorna mensagem de sucesso falsa; cada categoria tem comportamento documentado.
- Tarefas repetíveis consultam estado de domínio antes de agir; reconciliação e cancelamento usam chaves do domínio conforme ADR 0024.
- Testes de integração passam com serviços de teste reais quando exigidos; suites unitárias usam fakes.
**Dependências:** P0-01 a P0-06; ADRs 0023 e 0024 reconciliados com a implementação atual.

## P1 - importante

### P1-01 - Integrar transcrição efêmera e falhas tipadas

**ID:** P1-01  
**Título:** Implementar fluxo de áudio sem retenção  
**Objetivo:** Permitir captura por áudio sem armazenar bytes e com a mesma validação e guarda usadas em texto.  
**Contexto:** ADR 0012 escolhe Groq, reserva Cloudflare Workers AI, zero retenção e bytes apenas em memória. `TranscricaoPort` existe; FL-16 especifica o adaptador.  
**Mudança proposta:** Integrar adaptador de STT e fluxo de captura com descarte, timeout, erro categorizado e testes de privacidade.  
**Arquivos envolvidos:** `src/tehia/adaptadores/groq/`, `src/tehia/shared/portas/transcricao.py`, `src/tehia/modulos/captura/fluxos/`, `tests/unit/groq/`, `tests/contrato/test_transcricao.py`, ADR 0012/FL-16.  
**Critérios de aceite:**
- Áudio não é escrito em disco, banco ou log; testes verificam caminho de execução e dados registrados.
- Timeout, formato incompatível e quota retornam erro tipado, sem chamar extração com texto vazio.
- Transcrição passa pela guarda de crise antes do LLM.
- Confirmação de tarefa é igual à captura textual e permanece obrigatória.
- Provedor e credenciais são configuráveis sem dependência do domínio.
**Dependências:** P0-01, P0-05, P0-06 e ADR 0012.

### P1-02 - Formalizar política de clarificação e limite de tentativas

**ID:** P1-02  
**Título:** Evitar loops em dados ambíguos  
**Objetivo:** Tornar recuperável e finito o fluxo quando extração ou usuário não fornece dados suficientes.  
**Contexto:** O Theia tem expiração de pergunta, mas ainda precisa de política explícita de tentativas por etapa; IclinicAgentAi inspira limite e escalonamento, sem transplantar heurísticas de extração frágeis.  
**Mudança proposta:** Definir contador limitado no estado/fluxo, classes de ambiguidade e respostas localizadas; após o limite, oferecer reformulação simples ou alternativa segura.  
**Arquivos envolvidos:** `src/tehia/shared/conversa/estado.py`, `src/tehia/modulos/captura/fluxos/`, `src/tehia/modulos/conversa/textos/pt_br.toml`, testes unitários e de contrato.  
**Critérios de aceite:**
- Contador é associado a fluxo/passo e reiniciado somente após progresso confirmado.
- Cada erro de validação indica quais campos devem ser esclarecidos sem revelar dados sensíveis.
- Ao atingir limite configurado, o fluxo sai do ciclo de pergunta e usa fallback sem inventar dados.
- Tentativas e resultado são observáveis por código, sem texto original.
**Dependências:** P0-01, P0-02, P0-06.

### P1-03 - Definir contexto mínimo e política de memória

**ID:** P1-03  
**Título:** Especificar contexto temporário para capacidades de IA  
**Objetivo:** Garantir que prompts recebam somente dados necessários e consistentes com estado validado.  
**Contexto:** IclinicAgentAi envia histórico limitado, mas o Theia favorece estado estruturado e privacidade. Não há evidência de necessidade de reter histórico completo.  
**Mudança proposta:** Definir por capacidade os campos permitidos, origem, expiração e política de pseudonimização; iniciar sem histórico livre e adicionar resumo somente com necessidade comprovada.  
**Arquivos envolvidos:** `src/tehia/modulos/captura/`, `src/tehia/shared/conversa/contexto.py`, `docs/adrs/` se houver decisão arquitetural, testes de prompt e privacidade.  
**Critérios de aceite:**
- Cada campo injetado no prompt tem justificativa, tipo e política de retenção.
- Contexto não reintroduz texto bruto armazenado ou dado pessoal excluído pela pseudonimização.
- O comportamento para contexto ausente é pedir esclarecimento, não inferir valor silenciosamente.
- Qualquer resumo temporário tem limite, expiração e testes de exclusão.
**Dependências:** P0-02 a P0-04; revisão de privacidade.

### P1-04 - Reforçar observabilidade segura de IA

**ID:** P1-04  
**Título:** Medir qualidade e custo sem conteúdo pessoal  
**Objetivo:** Detectar regressões e consumo excessivo sem guardar conteúdo de conversa.  
**Contexto:** ADR 0021 define allowlist de logs; ADR 0011 e FL-11 preveem custo e limite diário.  
**Mudança proposta:** Instrumentar categoria de tarefa, versões de prompt/schema/modelo, latência, tentativas, classe de erro, uso e custo estimado, usando campos permitidos.  
**Arquivos envolvidos:** `src/tehia/observabilidade/`, `src/tehia/shared/portas/eventos.py`, adaptador OpenRouter, casos de uso de captura, testes de logs e ADRs 0011/0021.  
**Critérios de aceite:**
- Teste de captura de logs prova que texto, telefone, e-mail, chave e prompt renderizado nunca aparecem.
- Métricas distinguem sucesso validado, clarificação, recusa, timeout, quota e fallback.
- O custo é associado à operação por identificador não pessoal e não excede limite configurado sem evento de bloqueio.
- Campos adicionais não são aceitos por padrão fora da lista permitida.
**Dependências:** P0-03, P0-04 e implementação da allowlist de ADR 0021.

## P2 - futuro

### P2-01 - Avaliar classificação semântica de intenção

**ID:** P2-01  
**Título:** Avaliar classificador de intenção restrito  
**Objetivo:** Determinar com evidência se a classificação melhora o roteamento de texto livre sem interferir em comandos e opções.  
**Contexto:** IclinicAgentAi apresenta `extract_intent`, mas a confiança é simplificada e a implementação não deve ser copiada como decisão de segurança. Theia já prevê uma rota de IA opcional.  
**Mudança proposta:** Criar avaliação offline com amostras sintéticas/anônimas e conjunto fechado de intenções; só propor ativação se superar regras existentes em qualidade e custo.  
**Arquivos envolvidos:** `src/tehia/adaptadores/openrouter/`, roteador, testes de avaliação sem conteúdo real, ADR de decisão se adotado.  
**Critérios de aceite:**
- Avaliação mede precisão/recall por classe e taxa de abstenção; limiar de aceitação é aprovado antes do experimento.
- Saída fora do conjunto permitido é abstenção, nunca rota por fallback arbitrário.
- Crise, comandos, opções e fluxo ativo continuam sendo resolvidos antes do classificador.
- Classificador desligado por padrão e com limite de custo por usuário.
**Dependências:** P0-01 a P0-05, P1-04; evidência de falha relevante das regras atuais.

### P2-02 - Considerar resumo conversacional efêmero

**ID:** P2-02  
**Título:** Avaliar resumo temporário de contexto  
**Objetivo:** Reduzir repetição de perguntas em jornadas longas somente se estado estruturado for insuficiente.  
**Contexto:** IclinicAgentAi mantém últimas dez mensagens; essa estratégia aumenta superfície de dados e não deve ser adotada automaticamente no Theia.  
**Mudança proposta:** Fazer experimento com contexto sintético e comparar estado estruturado isolado com resumo curto, sem retenção de histórico bruto.  
**Arquivos envolvidos:** `src/tehia/modulos/conversa/`, contexto de IA, avaliação offline, ADR de privacidade caso a memória seja aprovada.  
**Critérios de aceite:**
- Existe caso de uso comprovado que não pode ser resolvido com estado estruturado atual.
- Resumo não inclui texto clínico, identificadores pessoais ou informação além do propósito do fluxo.
- TTL, exclusão e comportamento de falha são especificados antes de ativação.
- A qualidade melhora de forma mensurável sem exceder limite de custo aprovado.
**Dependências:** P1-03 e revisão jurídica/privacidade.

### P2-03 - Expandir capacidades de IA por evidência

**ID:** P2-03  
**Título:** Avaliar novas capacidades de IA por fluxo  
**Objetivo:** Evitar adotar geração ou agente geral por tendência; acrescentar somente capacidades com benefício mensurado.  
**Contexto:** IclinicAgentAi usa LLM em várias etapas de agendamento. No Theia, muitas respostas são determinísticas e já pertencem ao catálogo de textos.  
**Mudança proposta:** Para cada capacidade candidata (por exemplo, quebra de tarefa), comparar regras, prompt fechado e saída estruturada; registrar decisão e risco em ADR antes do desenvolvimento.  
**Arquivos envolvidos:** `docs/adrs/`, especificações OpenSpec correspondentes, portas e schemas do módulo escolhido, testes de avaliação.  
**Critérios de aceite:**
- Capacidade tem problema de usuário, métrica de sucesso, orçamento, dados permitidos e fallback definidos.
- Nenhum fluxo migra de determinístico para LLM sem avaliação comparativa e aprovação de privacidade.
- Integração permanece atrás de porta e não introduz execução livre de ferramentas.
- Feature flag desligada por padrão até gates funcionais e operacionais passarem.
**Dependências:** P0 completo; P1-04; decisão de produto específica para o fluxo.
