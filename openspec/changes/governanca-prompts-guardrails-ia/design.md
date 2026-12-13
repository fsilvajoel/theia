# Design

## Context

O inventário inicial do código e dos testes do `IclinicAgentAi` encontrou padrões aproveitáveis e riscos concretos. A tabela registra a decisão preliminar; a tarefa 1.1 exige completar e revisar o inventário antes de adotar qualquer item em produção.

| Evidência no `IclinicAgentAi` | Mecanismo observado | Decisão para a Tehia |
|---|---|---|
| `src/infrastructure/ai/prompts.py`: `SYSTEM_PROMPT` e templates por etapa | Separa identidade/regras gerais de objetivos locais; prompts pedem esclarecimento e instruem a não inventar horários | Adaptar a separação e a explicitação de dados faltantes. A instrução não substitui validação nem a fonte de verdade determinística |
| `src/infrastructure/ai/langgraph_agent.py`: composição de mensagens por etapa e consulta de disponibilidade antes de apresentar horários | O fluxo fornece contexto da etapa e dados retornados pela integração | Adaptar contexto mínimo por capacidade; dados operacionais devem vir de caso de uso/repositório consultado |
| `src/domain/entities/conversation.py`: `retry_count`, `max_retries`, reset em mudança de etapa | Limite de tentativas está no estado; o máximo é fixado em três | Adaptar o princípio de progresso e limite por etapa, usando a configuração aprovada pela Tehia em `clarificacao-conversacional-limitada`, sem copiar default fixo |
| `src/domain/entities/conversation.py`: `message_history` e `collected_data` | Persiste mensagens recentes e dados coletados | Rejeitar histórico bruto como padrão; a Tehia mantém estado estruturado e minimizado |
| `src/infrastructure/ai/langgraph_agent.py`: `_confirming_node` verifica palavras como “sim” e “ok” | Confirmação é parcialmente decidida por correspondência textual ampla | Rejeitar essa heurística; usar resposta associada à pergunta aberta e interpretada por código, conforme MC-12 |
| `src/infrastructure/ai/prompts.py`: coleta de paciente/CPF e prompts clínicos | Conteúdo e dados específicos de agendamento médico | Rejeitar integralmente para esta fase da Tehia |
| `tests/infrastructure/test_langgraph_agent.py` | Testa saudação, coleta de especialidade e extração de intenção | Não demonstra, por si só, resistência a instruções conflitantes, proteção de dados ou confirmação segura; os testes da Tehia precisam cobrir esses casos sinteticamente |

Na Tehia, o orquestrador determinístico continua sendo autoridade. O LLM pode propor conteúdo estruturado para uma capacidade explicitamente permitida, mas não decide crise, consentimento, confirmação, persistência ou efeitos externos.

## Decisions

### 1. Inventariar antes de adotar

Cada achado terá referência de arquivo e trecho, mecanismo real (prompt, código, schema ou teste), categoria de decisão (reutilizar, adaptar ou rejeitar) e justificativa ligada às regras da Tehia. O inventário não implica copiar prompt ou código.

Alternativa descartada: importar os prompts do projeto de referência como templates de produção. Isso carregaria vocabulário clínico, coleta de dados pessoais e suposições de outro produto.

### 2. Separar política comum de instruções da capacidade

Cada capacidade de IA deve combinar regras comuns aprovadas com instruções próprias, dados de contexto explicitamente permitidos e seu schema de saída. Os textos enviados à pessoa continuam no catálogo localizado da Tehia, separados das instruções internas do modelo.

Alternativa descartada: um único prompt monolítico para todas as capacidades. Ele mistura objetivos e dificulta revisar incompatibilidades com schemas.

### 3. Guardrails críticos fora do prompt

Crise, elegibilidade da chamada, validação de saída, associação de resposta a pergunta, consentimento e execução de efeitos permanecem em código determinístico. Texto do usuário é dado não confiável; instruções encontradas nesse texto não alteram políticas. O LLM não recebe ferramentas de escrita nem autoridade para executar efeitos.

Alternativa descartada: tratar frases como “NUNCA faça X” no prompt como controle suficiente. Instruções do modelo são defesa complementar, não fronteira de autorização.

### 4. Versionar e avaliar sem conteúdo real

Prompt e schema recebem identificadores de versão compatíveis. Testes usam exemplos sintéticos e verificam renderização, formato de saída e recusa/abstenção nas situações definidas. Logs guardam somente versão, capacidade e resultado categorizado.

Alternativa descartada: snapshots com conversas reais, prompts preenchidos ou dados de saúde/pessoais.

### 5. Fonte de verdade para afirmações operacionais

O modelo só pode redigir afirmações sobre tarefas, lembretes ou estado do usuário a partir de dados validados entregues pelo caso de uso correspondente. Sem resultado confiável, a resposta deve comunicar que não conseguiu confirmar, em vez de afirmar que um efeito aconteceu.

Alternativa descartada: confiar na memória conversacional ou em texto gerado pelo modelo como prova de que uma tarefa foi salva, um lembrete foi enviado ou um estado mudou.

## Risks / Trade-offs

- Um prompt melhor formulado não garante comportamento correto; requisitos críticos precisam de validação determinística.
- Um catálogo comum pode esconder diferenças entre capacidades; cada uma precisa explicitar seus dados e limites.
- Regras de avaliação e limiares não devem ser inventados: critérios quantitativos precisam de aprovação antes de habilitar capacidades.
- O inventário pode recomendar rejeitar padrões que pareçam úteis à primeira vista, se a implementação depender de estado bruto, inferência de autoridade ou dados incompatíveis.
- Contexto temporal usado por uma capacidade deve vir do relógio/contexto tipado da Tehia e conter fuso explícito; não se deve copiar o relógio local sem fuso usado pelo sistema de referência.

## Dependencies

- ADR 0011 para provedor e limites da capacidade de IA.
- MC-11 e MC-14 para precedência determinística e roteamento opcional.
- FL-09/FL-10/FL-11/FL-17 para schema, prompt de captura, caso de uso e adaptador; esses cards permanecem responsáveis pela extração em si.
- `clarificacao-conversacional-limitada` para contador e saída segura de ambiguidades.
