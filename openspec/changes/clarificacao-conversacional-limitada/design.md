# Design

## Context

O motor já representa estado por fluxo e etapa, limita os dados persistidos e trata respostas de opções por código. Os cards atuais cobrem a validade das perguntas e a nova tentativa técnica de JSON inválido, mas não determinam como evitar que uma pessoa fique presa em perguntas repetidas quando seus dados continuam ambíguos.

Esta change acrescenta uma política de recuperação ao fluxo que detecta a ambiguidade. Não cria um agente ou um roteador paralelo e não altera as regras de crise. A crise continua sendo tratada deterministicamente antes de qualquer clarificação ou chamada de IA.

## Decisions

### 1. Contar por fluxo e etapa

O contador pertence à etapa ativa e registra somente respostas que não resolvem os campos requeridos naquela etapa. Uma resposta que valide os dados e permita progresso zera o contador da etapa concluída. A mesma entrada reprocessada não incrementa o contador novamente.

Alternativa descartada: um contador global por usuário. Ele misturaria assuntos distintos e poderia encerrar um fluxo novo por tentativas feitas em outro.

### 2. Perguntas derivadas de validação explícita

O fluxo informa os campos ausentes ou inválidos e oferece uma pergunta curta ou opções fechadas quando possível. Resposta vaga, silêncio ou sugestão do modelo não preenche campo nem autoriza persistência. A resposta continua vinculada à pergunta aberta e ao fluxo proprietário, conforme MC-12 e FL-02.

Alternativa descartada: pedir ao LLM que decida se houve progresso ou que invente um valor provável. Isso tornaria a transição menos previsível e poderia converter ambiguidade em dado incorreto.

### 3. Limite configurado e falha segura

O limite é lido de `ConfiguracaoPort`; não há default embutido. A configuração deve ser tipada, validada e administrável conforme `gerenciamento-configuracoes-operacionais`. Se estiver ausente ou inválida, a etapa não inicia um ciclo repetitivo: encerra a tentativa atual com resposta localizada, sem persistir candidatos, e emite evento operacional sem texto da conversa.

Alternativa descartada: manter perguntas sem limite ou usar um número implícito quando a configuração falhar.

### 4. Apenas metadados mínimos

O estado guarda somente o contador necessário, vinculado ao fluxo e etapa. Eventos registram categoria, fluxo/etapa e resultado, sem mensagem, transcrição, prompt, dados pessoais ou dados de saúde.

Alternativa descartada: salvar histórico de mensagens ou resumo gerado por IA. Os documentos não demonstram uma necessidade que justifique ampliar a retenção de conteúdo.

## Risks / Trade-offs

- Um limite baixo pode encerrar cedo um fluxo acessível; o valor e a faixa configurável precisam de decisão do Joel e teste com linguagem simples.
- Um limite alto pode manter a fricção por mais turnos; a configuração inválida não deve levar a tentativas ilimitadas.
- Cada fluxo deve definir campos necessários e critérios de progresso localmente, respeitando a independência entre módulos.
- Esta change não autoriza qualquer pergunta sobre diagnóstico, medicação, humor ou outro dado de saúde. A bateria do dia não é dado de saúde e continua sujeita à flag, ao consentimento e ao ciclo de vida já especificados.

## Dependencies

- `gerenciamento-configuracoes-operacionais` para administração auditável da nova chave, sem default oculto.
- MC-01/MC-04/MC-09/MC-12 e FL-09 a FL-12 para estado, execução de fluxo, respostas e captura.
