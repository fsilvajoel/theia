# Spec Delta

## Purpose

Permite que a pessoa veja e registre o próprio progresso na Tehia de dentro do Muse, por poucas ferramentas, sem expor dados de outras pessoas nem dados de saúde.

## ADDED Requirements

### Requirement: Conector desligado por padrão
O conector SHALL existir apenas quando `MUSE_ATIVO` estiver ligada. Desligada ou vazia, suas rotas MUST responder como inexistentes e o restante da API MUST seguir igual.

#### Scenario: Flag ausente
- **WHEN** a API sobe sem variáveis `MUSE_*`
- **THEN** ela inicia normalmente e as rotas do conector respondem 404

#### Scenario: Ligado sem configuração obrigatória
- **WHEN** `MUSE_ATIVO` está ligada sem URL base ou segredo, ou com URL base sem HTTPS fora da máquina local
- **THEN** a API recusa subir com uma mensagem que nomeia a variável, sem mostrar valores

### Requirement: Conjunto fechado de ferramentas
O conector SHALL oferecer por MCP em Streamable HTTP exatamente `ver_progresso`, `proxima_acao`, `registrar_conclusao` e `ver_guilda`, com descrições factuais, marcando as de leitura e a de escrita. Nenhuma MUST aceitar texto livre.

#### Scenario: Listagem das ferramentas
- **WHEN** um cliente autenticado lista as ferramentas
- **THEN** recebe as quatro, três marcadas como leitura e `registrar_conclusao` como escrita

### Requirement: Ver progresso
`ver_progresso` SHALL devolver pontos de hoje, meta do dia, atividades concluídas hoje, sequência atual e maior, no fuso da pessoa. A consulta MUST NOT alterar dados. Sem meta escolhida, MUST usar a meta sugerida.

#### Scenario: Dia com atividades
- **WHEN** a pessoa concluiu duas atividades hoje
- **THEN** a resposta traz os pontos, a meta, o total 2 e as sequências

#### Scenario: Pessoa nova
- **WHEN** a pessoa não tem histórico
- **THEN** a resposta traz zeros e a meta sugerida, em tom acolhedor

### Requirement: Próxima ação
`proxima_acao` SHALL devolver no máximo uma tarefa pendente, com texto, peso e identificador. A escolha MUST priorizar as atrasadas e as de hoje pela mais antiga, depois as sem data pela criação, e MUST NOT escolher as de dias futuros.

#### Scenario: Há tarefa para hoje
- **WHEN** há uma tarefa para hoje e outra sem data
- **THEN** a de hoje é devolvida

#### Scenario: Nada pendente
- **WHEN** não há tarefa elegível
- **THEN** a resposta diz isso sem cobrança e indica que dá para anotar pelo WhatsApp

### Requirement: Registrar conclusão
`registrar_conclusao` SHALL concluir uma tarefa pendente da própria pessoa pelo mesmo caminho de pontos do WhatsApp e devolver pontos do dia e meta. Repetir a chamada MUST NOT pontuar de novo. A conclusão MUST contar como resposta ao lembrete e encerrar os próximos toques. Uma resposta atrasada no WhatsApp ao lembrete dessa tarefa MUST NOT concluir nem adiar outra.

#### Scenario: Primeira conclusão
- **WHEN** a pessoa registra uma tarefa pendente
- **THEN** ela fica concluída, os pontos entram uma vez e a resposta mostra o novo total

#### Scenario: Chamada repetida
- **WHEN** a mesma tarefa é registrada de novo
- **THEN** o total não muda e a resposta é de sucesso

#### Scenario: Tarefa já lembrada
- **WHEN** a tarefa tinha lembrete sem resposta
- **THEN** nenhum toque posterior é enviado e ela não conta como lembrete ignorado

#### Scenario: Resposta atrasada no WhatsApp
- **WHEN** a tarefa lembrada por último é concluída pelo Muse e a pessoa depois responde "1" àquele lembrete
- **THEN** nenhuma outra tarefa é concluída

#### Scenario: Tarefa inexistente ou não pontuável
- **WHEN** o identificador não corresponde a uma tarefa que possa ser concluída
- **THEN** nada muda e a resposta é neutra, sem culpa

### Requirement: Resumo de guilda
`ver_guilda` SHALL devolver, para cada guilda da própria pessoa, nome, total de integrantes, posição, dias na meta e percentual dela. MUST NOT devolver apelidos ou números de outros integrantes, código de convite ou link de ranking.

#### Scenario: Pessoa em uma guilda
- **WHEN** a pessoa faz parte de uma guilda
- **THEN** recebe o resumo dela sem dados de outros integrantes

#### Scenario: Guildas indisponíveis
- **WHEN** guildas estão desligadas, ainda não abriram para a pessoa ou ela não está em nenhuma
- **THEN** a resposta explica o caso sem erro e sem cobrança

### Requirement: Minimização de dados
As respostas SHALL conter só o necessário à ferramenta chamada e MUST NOT conter telefone, identificador interno de pessoa, bateria do dia ou dado de saúde. Logs e eventos MUST NOT conter texto de tarefa, telefone, código ou token.

#### Scenario: Uso registrado
- **WHEN** uma ferramenta é chamada
- **THEN** fica registrado o canal Muse, a ferramenta, o resultado e o momento, sem conteúdo da tarefa

### Requirement: Limite de uso e origem
O conector SHALL limitar chamadas por token e tentativas de autorização por origem, e MUST recusar requisições com cabeçalho de origem ou host não permitido.

#### Scenario: Excesso de chamadas
- **WHEN** um token passa de 30 chamadas em um minuto
- **THEN** as seguintes recebem erro de limite, sem efeito sobre os dados

#### Scenario: Host inesperado
- **WHEN** a requisição chega com host diferente do configurado
- **THEN** ela é recusada
