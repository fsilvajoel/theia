# Máquina de Estados do Atendimento

## Como funciona

O atendimento é dividido em etapas explícitas, como saudação, coleta de especialidade, preferência de médico, consulta de disponibilidade, escolha de horário, dados do paciente, confirmação e conclusão. O estado atual da conversa determina qual nó do grafo será executado na próxima mensagem.

Cada nó lê a mensagem atual, atualiza dados coletados e decide a próxima etapa. Ao finalizar uma resposta, o fluxo pode encerrar a interação daquela mensagem e aguardar o próximo turno do usuário.

## Problema resolvido

Evita que o agente trate cada mensagem como uma operação isolada. Também torna o progresso da conversa previsível e limita o conjunto de ações disponíveis em cada momento.

## Benefício

Oferece uma estrutura explícita para conversar em múltiplos turnos, reduzir transições inválidas e identificar facilmente a etapa em que o usuário interrompeu ou apresentou dados incompletos.

## Como aplicar no Theia

Pode servir como referência para separar estados conversacionais já existentes, como onboarding, check-in, captura de tarefas, confirmação e conclusão. Os estados podem continuar sendo controlados pela máquina de estados do Theia, mas cada estado pode ter um contrato claro de dados necessários e próxima transição permitida.

# Grafo de Nós Especializados

## Como funciona

LangGraph organiza o agente como um grafo de nós. Há um nó de roteamento e nós separados para saudação, coleta de dados, consulta externa, confirmação, agendamento, conclusão e erro. As arestas condicionais levam o estado atual ao nó correspondente.

O estado compartilhado contém a mensagem do usuário, a etapa atual, os dados coletados, o histórico, a resposta gerada e possíveis erros. A implementação do grafo executa o estado até que uma transição indique o fim daquela resposta.

## Problema resolvido

Mantém o raciocínio conversacional organizado em unidades pequenas, em vez de concentrar parsing, regras de negócio, chamadas externas e geração de texto em uma única função.

## Benefício

Facilita leitura, testes isolados, substituição de um nó e evolução gradual do fluxo. Também permite que uma etapa execute ações determinísticas ou uma chamada externa sem misturá-las à definição geral da conversa.

## Como aplicar no Theia

Os módulos do Theia podem representar brain dump, quebra de tarefa, check-in, crise e lembrete como nós especializados sob um orquestrador comum. Cada nó pode receber entrada, estado e portas necessárias, deixando a IA responsável pela linguagem e não pela execução integral das regras.

# Prompt por Etapa

## Como funciona

O projeto combina um prompt sistêmico geral com prompts auxiliares específicos da etapa atual. O prompt geral define identidade, idioma, nível de concisão e responsabilidades. Cada etapa adiciona instruções próprias, dados já conhecidos e o objetivo daquela resposta.

Os prompts de disponibilidade, coleta de dados e confirmação recebem contexto adicional já estruturado. Isso evita depender apenas do histórico livre da conversa.

## Problema resolvido

Reduz instruções ambíguas e mantém o agente focado no que precisa realizar em cada turno. O contexto necessário é fornecido de forma explícita, em vez de exigir que o modelo reconstrua toda a intenção a partir do histórico.

## Benefício

Melhora previsibilidade, facilita testes de comportamento por etapa e permite reutilizar instruções comuns sem duplicá-las em todos os prompts.

## Como aplicar no Theia

O texto localizado pode continuar sendo usado para respostas de interface, enquanto prompts por etapa podem informar objetivo, campos faltantes, opções permitidas e formato esperado para brain dump, tarefas, check-ins e lembretes.

# Intervenção do Sistema antes da Intervenção Livre

## Como funciona

O prompt de sistema informa personalidade, responsabilidades e regras permanentes. Os prompts auxiliares trazem o objetivo da etapa e os dados relevantes. Em seguida, a mensagem humana é entregue separadamente como entrada da geração.

Isso cria uma hierarquia clara entre identidade do agente, instrução operacional e conteúdo fornecido pelo usuário.

## Problema resolvido

Diminui a chance de a mensagem do usuário substituir ou alterar a função do agente e permite distinguir instruções permanentes de dados dinâmicos da conversa.

## Benefício

Torna o comportamento mais estável, facilita manutenção e permite variar contexto sem reconstruir toda a personalidade do agente.

## Como aplicar no Theia

O sistema pode usar um prompt-base para tom TDAH-amigável e seguro, seguido de prompts fechados por fluxo. Conteúdo enviado pelo usuário deve aparecer como dado da interação, não como instrução da própria política.

# Contratos de Dados com Pydantic

## Como funciona

Entradas e saídas dos casos de uso são representadas por DTOs Pydantic. Eles descrevem campos obrigatórios, opcionalidade, formatos, valores padrão e metadados da operação.

As entidades de domínio também usam Pydantic, validando telefone e CPF, mantendo status tipados e encapsulando transições como confirmar, agendar e cancelar.

## Problema resolvido

Validação é feita na fronteira de entrada e em objetos de domínio, reduzindo a propagação de dados incompletos ou inválidos para regras e integrações.

## Benefício

Os contratos tornam a interface explícita, geram validação automática e permitem que a IA produza ou receba dados estruturados com menos ambiguidade.

## Como aplicar no Theia

Casos de uso podem definir DTOs separados para capturar tarefas, quebrar uma tarefa, confirmar lembrete e registrar check-in. Entidades podem validar dados sensíveis e impedir estados inválidos antes de persistir ou chamar uma integração.

# Estado Conversacional Persistente

## Como funciona

O estado contém a etapa atual, dados já coletados, referências a entidades, histórico limitado e contadores de tentativa. Cada nova mensagem recupera o estado pelo identificador do usuário, adiciona a mensagem, executa o agente e persiste o estado atualizado.

Conversa inativa é reiniciada após o timeout. O histórico é limitado às mensagens mais recentes e o estado é armazenado com TTL.

## Problema resolvido

O canal não mantém sessão de forma nativa e precisa reconstruir o progresso da conversa entre mensagens.

## Benefício

Permite retomada segura, reduz dependência do histórico completo e controla consumo de memória e contexto do modelo.

## Como aplicar no Theia

O estado persistido pode guardar fluxo ativo, dados já capturados, próxima ação esperada e contagem de tentativas. A estratégia pode reaproveitar o estado atual do motor sem acoplar o domínio a Redis ou ao formato específico do canal.

# Fonte de Verdade das Operações Externas

## Como funciona

O agente não afirma que um horário existe apenas por inferência. Antes de apresentá-lo, chama um caso de uso de disponibilidade, que consulta o cliente externo e valida os dados retornados.

As informações externas são convertidas em objetos de domínio com campos como data, médico, especialidade e clínica. Horários passados e horários muito próximos podem ser removidos por regras de negócio.

## Problema resolvido

Evita alucinação sobre disponibilidade e impede que o modelo construa dados de sistemas que não foram consultados.

## Benefício

A IA gera linguagem para opções reais, enquanto disponibilidade e filtros permanecem sob responsabilidade de sistemas determinísticos.

## Como aplicar no Theia

O modelo pode ser usado para Google Agenda, lembretes, tarefas e rotinas: a IA pode organizar e apresentar dados, mas o estado efetivo vem de repositórios ou integrações consultadas por casos de uso. O Theia já separa essas responsabilidades por portas.

# Confirmação Explícita antes de Efeito Externo

## Como funciona

Após coletar especialidade, horário e dados do paciente, o agente apresenta um resumo completo e aguarda uma confirmação positiva. Somente após confirmação a etapa muda para agendamento e chama o caso de uso externo.

O fluxo separa confirmar dados do usuário de efetivamente criar a consulta no sistema externo.

## Problema resolvido

Impede que detalhes incompletos ou mal interpretados desencadeiem uma ação irreversível.

## Benefício

Aumenta segurança, gera um ponto claro de consentimento e separa a fase de linguagem da fase de execução.

## Como aplicar no Theia

Brain dumps podem mostrar uma lista interpretada antes de criar tarefas. A quebra de tarefa pode exigir confirmação antes de salvar subtarefas. Cancelamentos e alterações relevantes podem usar um resumo seguido de confirmação explícita.

# Resposta Estruturada seguida de Dados Determinísticos

## Como funciona

A LLM gera a resposta conversacional, mas dados críticos são extraídos por padrões ou funções específicas e mantidos no estado. Especialidades são comparadas com uma lista permitida, horários são selecionados por número ou data e CPF é validado por formato.

O modelo pode explicar o próximo passo, enquanto uma função determina se o dado foi realmente coletado.

## Problema resolvido

Texto livre é ambíguo e não deve ser a única fonte para decidir transições de estado ou executar ações.

## Benefício

Mantém decisões críticas previsíveis e permite validar a interpretação antes de avançar o fluxo.

## Benefício adicional

As regras podem ser testadas independentemente da geração de linguagem e permitem evolução para extratores mais sofisticados sem alterar o fluxo geral.

## Como aplicar no Theia

O texto livre pode ser convertido em candidatos estruturados, mas comandos, crise, consentimento e alteração de estado crítico devem ser processados por regras determinísticas antes ou independentemente da IA.

# Recuperação de Ambiguidade com Clarificação

## Como funciona

Quando o agente não identifica especialidade ou escolha de horário, solicita esclarecimento educadamente em vez de assumir. Quando existem dados parcialmente coletados, o prompt informa quais informações já existem e quais ainda faltam.

Ao alcançar o limite de tentativas, o estado possui um contador que permite uma estratégia de escalonamento para atendimento humano.

## Problema resolvido

Ambiguidade em linguagem natural pode levar a seleção de uma opção errada ou a loops sem progresso.

## Benefício

Aumenta confiança, evita interpretações silenciosas e cria uma saída controlada para casos em que o modelo não resolve a informação.

## Como aplicar no Theia

Pode ser aplicado a extração de horários, tarefas, prioridades e rotinas. A partir de um número limitado de tentativas, o fluxo pode oferecer opções, pedir reformulação ou encaminhar para intervenção humana.

# Resposta Amigável de Erro e Degradação Controlada

## Como funciona

Cada falha de integração ou processamento é convertida em uma mensagem curta e empática. O usuário pode tentar novamente ou solicitar alternativa humana. O estado pode ser movido para uma etapa de erro.

A resposta HTTP do webhook é enviada rapidamente e o processamento ocorre em uma tarefa em segundo plano.

## Problema resolvido

Falhas técnicas não devem vazar detalhes internos ao usuário nem bloquear o recebimento de novas mensagens.

## Benefício

Mantém o canal responsivo, preserva uma experiência consistente e separa o reconhecimento do webhook da execução longa.

## Como aplicar no Theia

Falhas de LLM, STT, fila ou integrações devem produzir mensagens já conhecidas e não uma interpretação improvisada pelo modelo. O processamento pesado pode continuar em workers enquanto o canal retorna confirmação rápida.

# Detecção de Intenção como Serviço Separado

## Como funciona

A interface do provedor de IA declara uma operação de classificação de intenção. A implementação solicita ao modelo uma das intenções conhecidas e retorna uma intenção com uma estimativa simplificada de confiança.

Essa classificação é separada da execução completa do grafo e pode ser usada como estágio rápido de roteamento.

## Problema resolvido

Algumas mensagens podem alterar o objetivo da conversa antes que o fluxo atinja a próxima etapa esperada.

## Benefício

Permite reconhecer agendamento, cancelamento, consulta de horários, dúvida ou outra intenção sem executar imediatamente toda a lógica de um caso de uso.

## Como aplicar no Theia

Intenção pode funcionar como uma classificação auxiliar para roteamento entre tarefas, lembrete, check-in, crise e dúvidas. A decisão crítica continua limitada por regras e pelo fluxo principal.

# Portas de IA e Integrações Externas

## Como funciona

O domínio depende de interfaces abstratas para provedor de IA, API clínica e canal de mensagens. Implementações concretas são conectadas por injeção de dependência.

Isso permite trocar OpenAI, iClinic ou WhatsApp sem alterar diretamente os casos de uso. Interfaces como `AIProvider`, `ClinicAPIClient` e `MessagingProvider` encapsulam operações relevantes.

## Problema resolvido

Evita acoplamento entre regras de negócio, framework web e fornecedores externos.

## Benefício

Melhora substituibilidade, teste com mocks e evolução independente de provedores.

## Como aplicar no Theia

O padrão é diretamente compatível com as portas já previstas no projeto, incluindo `AIPort`, `ChannelPort`, porta de transcrição e portas de fila. Implementações podem ser trocadas sem alterar o motor de conversa.

# Casos de Uso como Comandos de Negócio

## Como funciona

Cada operação relevante é encapsulada em um caso de uso com entrada, saída e dependências explícitas. Processar mensagem, consultar disponibilidade, agendar e cancelar são unidades separadas.

Os casos de uso validam dados, chamam repositórios e integrações, aplicam regras e produzem mensagens ou resultados tipados.

## Problema resolvido

Evita que a lógica de negócio seja distribuída entre o grafo de IA, o endpoint HTTP e o cliente externo.

## Benefício

Cada operação possui uma fronteira testável e reutilizável. O agente passa a orquestrar casos de uso, em vez de implementar diretamente toda a regra de negócio.

## Como aplicar no Theia

Operações como registrar check-in, concluir tarefa, reagendar lembrete e cancelar sequência podem seguir DTOs e casos de uso separados. O orquestrador conversacional chama esses componentes sem conhecer detalhes de persistência ou transporte.

# Limite de Contexto e Histórico Recente

## Como funciona

Cada estado guarda apenas as últimas mensagens, com limite configurado. Os dados estruturados permanecem separados do histórico textual, permitindo que o agente receba somente o contexto necessário.

O estado inclui informações já extraídas, como especialidade, médico, horário e dados do paciente.

## Problema resolvido

O envio de todo o histórico pode aumentar custo e risco de inconsistência. Informações antigas podem competir com o estado atual da conversa.

## Benefício

Reduz tamanho de contexto, evita reprocessamento desnecessário e mantém dados críticos em formato explícito.

## Como aplicar no Theia

A mensagem atual pode ser combinada com estado estruturado, resumo de contexto e histórico curto. Dados sensíveis ou clínicos podem ser representados por identificadores e referências em vez de serem repetidos em cada prompt.

# Webhook rápido com processamento posterior

## Como funciona

O endpoint verifica o webhook, valida o payload com Pydantic e retorna imediatamente após registrar tarefas de processamento em segundo plano. A conversa completa é executada fora da chamada síncrona ao canal.

Há validação do modo de inscrição e do token de verificação antes de aceitar o desafio do WhatsApp.

## Problema resolvido

Integrações externas podem impor limites de resposta curta e não devem esperar por chamadas de IA ou APIs internas.

## Benefício

Reduz timeouts e mantém o recebimento de mensagens responsivo. Processamento lento fica isolado da confirmação entregue à plataforma.

## Como aplicar no Theia

O recebimento por Evolution ou WhatsApp pode continuar deduplicando, retornando rapidamente e enfileirando o processamento. O worker pode executar IA, persistência e integração sem acoplar o tempo de resposta do webhook ao custo da geração.

# Rate Limit e Proteção de Custos

## Como funciona

Um middleware limita a quantidade de requisições por endereço em uma janela de tempo configurável. A configuração define se a proteção está ativa e os limites permitidos.

Erros fora do fluxo esperado podem ser capturados por middleware global e convertidos em uma resposta uniforme.

## Problema resolvido

Reduz abuso, consumo excessivo de APIs pagas e sobrecarga do serviço.

## Benefício

Protege disponibilidade e custos operacionais. Centraliza o tratamento de exceções sem espalhar a lógica por todas as rotas.

## Como aplicar no Theia

Pode proteger webhook, painéis e APIs. No contexto conversacional, o controle pode considerar usuário, canal ou tenant, além de limitar chamadas externas, geração de IA e reexecução de tarefas.
