## ADDED Requirements

### Requirement: Pedidos ao bot entendidos sem IA
O sistema SHALL reconhecer por regras pedidos de lista, ajuda, progresso, desafio e pausa escritos livremente, sem chamar IA e sem criar tarefa.

#### Scenario: pedir a lista com as próprias palavras
- **WHEN** a pessoa cadastrada manda "Mostra todos os itens da lista"
- **THEN** recebe a lista de tarefas e nenhuma tarefa é criada

#### Scenario: frase que é tarefa
- **WHEN** a pessoa manda "mostrar o relatório pro chefe"
- **THEN** segue para a captura como tarefa

### Requirement: Nada destrutivo por frase livre
O sistema SHALL NOT apagar tarefas ou dados a partir de "apaga tudo", "limpa a lista" ou reclamações.

#### Scenario: apagar tudo
- **WHEN** a pessoa manda "apaga tudo"
- **THEN** recebe a orientação e nada é removido

#### Scenario: reclamação
- **WHEN** a pessoa manda "não era isso"
- **THEN** recebe o pedido de desculpa com a sugestão de DESFAZ e nada é desfeito

### Requirement: Resposta quando não há tarefa
O sistema SHALL orientar LISTA e AJUDA, e não saudar, quando a mensagem não tiver tarefa; na segunda vez seguida SHALL mandar a ajuda.

#### Scenario: mensagem sem tarefa
- **WHEN** a extração devolve vazio para mensagem não encaminhada
- **THEN** a resposta orienta LISTA e AJUDA

### Requirement: Aviso de mensagem perdida
O sistema SHALL avisar uma única vez a pessoa cuja mensagem ficou sem processamento.

#### Scenario: duas varreduras
- **WHEN** a mesma mensagem órfã vencida é vista em duas varreduras
- **THEN** há um só aviso e um só registro de erro
