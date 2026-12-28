# Spec Delta

## Purpose

Permite criar um desafio com assunto fechado, convidar por link e acompanhar o grupo pela web, sem expor tarefa privada. O dia ativo de quem fez coisas privadas conta para o grupo, sem revelar o que foi feito.

## ADDED Requirements

### Requirement: Assuntos fechados
Um desafio SHALL ter um assunto da lista fechada: estudos, leitura, idiomas, projeto pessoal ou criação. A Tehia MUST NOT classificar ou adivinhar o assunto de uma tarefa privada, e tudo fora da lista é privado.

#### Scenario: Criar desafio com assunto da lista
- **WHEN** a pessoa escolhe um dos cinco assuntos
- **THEN** o desafio é criado com esse assunto e o nome automático "Leitura · ana · 21 dias"

#### Scenario: Tarefa fora da lista
- **WHEN** a pessoa conclui uma tarefa que não corresponde a nenhum assunto
- **THEN** a tarefa é tratada como privada e não é associada a nenhum desafio

### Requirement: Ponto e dia ativo
O ponto de um desafio SHALL ser no máximo 1 por pessoa, por desafio e por dia. O dia ativo SHALL seguir o fuso da pessoa, e a pessoa MUST poder marcar ou desfazer só hoje e ontem. Marcar o dia MUST valer ponto só naquele desafio e MUST NOT dar pontos pessoais 1, 3 ou 5.

#### Scenario: Marcou o dia no desafio
- **WHEN** a pessoa marca o dia no desafio
- **THEN** ela recebe 1 ponto naquele desafio e o dia conta como ativo

#### Scenario: Só concluiu tarefa privada
- **WHEN** a pessoa concluiu só tarefa privada, como uma faxina ou mudança, e não marcou o dia no desafio
- **THEN** ela fica com 0 ponto no desafio, o dia conta como ativo e a sequência dela continua

#### Scenario: Marcou e concluiu tarefa privada no mesmo dia
- **WHEN** a pessoa marca o dia no desafio e também concluiu tarefa privada no mesmo dia
- **THEN** ela tem 1 ponto e um só dia ativo

#### Scenario: Nada no dia
- **WHEN** a pessoa não marcou o dia no desafio e não concluiu nenhuma tarefa
- **THEN** ela fica com 0 ponto e o dia não conta como ativo

#### Scenario: Marcação em outro fuso
- **WHEN** a pessoa marca ou desfaz o dia de hoje ou de ontem, no fuso dela
- **THEN** a marcação vale para esse dia local e não para outro

#### Scenario: Dia ativo em mais de um desafio
- **WHEN** a pessoa está em dois desafios e tem um dia ativo
- **THEN** o dia ativo conta em ambos, e o ponto de cada desafio é contado separadamente

### Requirement: Total do grupo
O total de dias ativos do grupo SHALL aparecer como um número só, e MUST aparecer só com 4 ou mais participantes. Dia ativo que veio só de tarefa privada MUST entrar no total do grupo no dia seguinte.

#### Scenario: Grupo com 4 ou mais participantes
- **WHEN** o desafio tem 4 ou mais participantes
- **THEN** o grupo vê o total de dias ativos, por exemplo "Grupo: 23 de 63 dias"

#### Scenario: Grupo com menos de 4 participantes
- **WHEN** o desafio tem menos de 4 participantes
- **THEN** o total não aparece e o grupo vê só pontos e feed

#### Scenario: Dia de tarefa privada
- **WHEN** um dia ativo veio só de tarefa privada
- **THEN** ele entra no total do grupo no dia seguinte, e não no mesmo dia

### Requirement: Apelido e pontos visíveis
O grupo SHALL ver o apelido e os pontos de cada participante no desafio.

#### Scenario: Placar com três primeiros
- **WHEN** a pessoa abre o desafio
- **THEN** o placar mostra apelido e pontos, ordenados por pontos, com os 3 primeiros e a linha da própria pessoa

#### Scenario: Pessoa fora dos três primeiros
- **WHEN** a pessoa não está entre os 3 primeiros
- **THEN** a linha dela aparece sem número de posição

#### Scenario: Empate
- **WHEN** duas pessoas têm os mesmos pontos
- **THEN** elas dividem a posição

### Requirement: Marcação visível no feed
O feed SHALL mostrar "Ana leu hoje" só quando a pessoa marca o dia no desafio, usando a frase pronta do assunto. Cada marcação MUST aceitar uma reação 👏 por pessoa.

#### Scenario: Marcação no feed
- **WHEN** a pessoa marca o dia no desafio de leitura
- **THEN** o feed mostra "Ana leu hoje" e o horário não aparece

#### Scenario: Frase pronta por assunto
- **WHEN** a marcação é de um desafio de estudos, idiomas, projeto pessoal ou criação
- **THEN** o feed usa "Ana estudou hoje", "Ana praticou um idioma hoje", "Ana avançou no projeto hoje" ou "Ana criou algo hoje", conforme o assunto

#### Scenario: Reação repetida
- **WHEN** uma pessoa toca duas vezes em 👏 na mesma marcação
- **THEN** existe uma reação só

### Requirement: Dia ativo de cada pessoa oculto
O grupo MUST NOT ver o dia ativo de cada pessoa, e a Tehia MUST NOT mostrar quem não apareceu.

#### Scenario: Dia ativo só de tarefa privada
- **WHEN** Ana tem dia ativo só por tarefa privada
- **THEN** o grupo não vê que ela teve dia ativo, e vê só o total em número

#### Scenario: Quem não apareceu
- **WHEN** uma pessoa do desafio não marcou nada no dia
- **THEN** o grupo não vê que ela não apareceu

### Requirement: Tarefa privada nunca aparece no grupo
Texto, assunto, horário e quantidade de tarefa privada MUST NOT aparecer para outra pessoa, em nenhum canal, nem no feed, no placar, no total ou em reação.

#### Scenario: Conclusão privada com texto marcador
- **WHEN** uma pessoa conclui tarefa privada com um texto marcador
- **THEN** o texto, o horário e a quantidade não aparecem em nenhuma resposta do grupo

### Requirement: Convite por link
Um desafio SHALL ser entrado por link com token secreto, no formato `<WEB_URL_BASE>/convite/<token>`. Antes de entrar, o visitante MUST ver só o assunto, a duração e o apelido de quem criou. O token MUST NOT ser gravado em texto puro no banco.

#### Scenario: Visitante sem conta
- **WHEN** alguém sem conta abre o link de convite
- **THEN** vê o resumo do desafio, o botão de entrar e é levado ao cadastro antes de voltar ao convite

#### Scenario: Visitante com conta
- **WHEN** alguém com conta abre o link e toca em entrar
- **THEN** entra no desafio e vê a tela do grupo

#### Scenario: Entrada depois do início
- **WHEN** alguém entra depois do início do desafio
- **THEN** a pessoa não vê a contagem de dias perdidos e os dias dela contam a partir da entrada

#### Scenario: Entrada até o 3º dia
- **WHEN** alguém tenta entrar depois do 3º dia do desafio
- **THEN** a entrada é recusada e a pessoa vê uma mensagem gentil

### Requirement: Limite de pessoas
Um desafio SHALL ter de 2 a 10 pessoas. O desafio grátis aceita até 4 pessoas, e o liberado pelo Joel aceita até 10. A entrada MUST ser atômica: sem vaga, só uma das pessoas que tentaram entra.

#### Scenario: Última vaga disputada
- **WHEN** duas pessoas tocam em entrar na última vaga ao mesmo tempo
- **THEN** só uma entra e a outra vê uma mensagem gentil

#### Scenario: Desafio grátis cheio
- **WHEN** o desafio grátis já tem 4 pessoas
- **THEN** a entrada de uma quinta pessoa é recusada

#### Scenario: Toque repetido em entrar
- **WHEN** a pessoa toca duas vezes em entrar
- **THEN** ela entra uma vez só

### Requirement: Remoção e saída
A pessoa SHALL poder sair de um desafio quando quiser. O dono MAY remover alguém. Ao sair ou ser removida, a pessoa MUST deixar de aparecer no grupo, e as pontuações, marcações e reações dela MUST sumir do desafio. O total do grupo MUST NOT cair: os dias já somados ficam num número sem ligação com a pessoa. Os dias ativos dela própria MUST ser preservados na conta. A remoção MUST trocar o link de convite, e o link antigo MUST NOT funcionar para a pessoa removida.

#### Scenario: Pessoa sai
- **WHEN** a pessoa toca em sair do desafio
- **THEN** pontos, marcações e reações dela somem do grupo

#### Scenario: Total depois da saída
- **WHEN** uma pessoa sai, é removida ou apaga a conta e o desafio segue com 4 ou mais participantes
- **THEN** o total do grupo é o mesmo de antes

#### Scenario: Dias ativos de quem sai
- **WHEN** a pessoa sai ou é removida e continua com a conta
- **THEN** os dias que ela marcou continuam contando como dias ativos dela

#### Scenario: Dono remove alguém
- **WHEN** o dono remove uma participante
- **THEN** o link é trocado e a participante removida não entra pelo link antigo

#### Scenario: Dono sai
- **WHEN** o dono sai do desafio
- **THEN** a posse passa para quem entrou primeiro

#### Scenario: Último participante sai
- **WHEN** não sobra ninguém no desafio
- **THEN** o desafio é apagado

### Requirement: Acesso restrito
Quem não participa do desafio MUST receber a mesma resposta para desafio alheio e para desafio inexistente. Quem não participa MUST NOT ler, marcar ou reagir.

#### Scenario: Desafio alheio
- **WHEN** uma pessoa tenta ler um desafio do qual não participa
- **THEN** recebe a mesma resposta de um desafio que não existe

#### Scenario: Link antigo
- **WHEN** alguém usa um link já trocado
- **THEN** o link não funciona e a pessoa vê a mesma resposta de link inválido

### Requirement: Liberação do desafio
O primeiro desafio criado SHALL ser grátis, uma única vez por conta: sair dele ou ele ser apagado não devolve o grátis. Do segundo em diante, o desafio MUST nascer aguardando liberação e MUST NOT aceitar entrada até o Joel liberar, pelo comando de operação. A liberação repetida MUST NOT mudar nada.

#### Scenario: Primeiro desafio
- **WHEN** a pessoa cria o primeiro desafio
- **THEN** ele é criado e aceita até 4 pessoas

#### Scenario: Segundo desafio
- **WHEN** a pessoa cria o segundo desafio
- **THEN** ele fica aguardando liberação e não aceita entrada

#### Scenario: Entrada em desafio aguardando liberação
- **WHEN** alguém toca em entrar num desafio que aguarda liberação
- **THEN** a API responde 409 `aguardando_liberacao` e a pessoa não entra

#### Scenario: Grátis já usado
- **WHEN** a pessoa sai do primeiro desafio e cria outro
- **THEN** o novo nasce aguardando liberação

#### Scenario: Liberação depois do início
- **WHEN** o Joel libera um desafio depois do início escolhido
- **THEN** o desafio começa no dia da liberação e aceita até 10 pessoas

#### Scenario: Liberação repetida
- **WHEN** o comando de liberação é executado de novo no mesmo desafio
- **THEN** nada muda

### Requirement: Criar, convidar e encerrar
A pessoa SHALL criar um desafio com assunto, duração de 7 ou 21 dias e data de início, e MUST poder repetir o desafio com os mesmos convidados. Cada convidado MUST aceitar de novo.

#### Scenario: Desafio encerrado
- **WHEN** o desafio chega ao fim
- **THEN** o grupo vê o resultado; a mensagem final fala do que o grupo somou

#### Scenario: Meta não atingida
- **WHEN** o grupo não atinge a meta
- **THEN** a mensagem final fala do que o grupo somou, sem cobrança

#### Scenario: Repetir com os mesmos convidados
- **WHEN** a pessoa repete o desafio
- **THEN** cada convidado precisa aceitar de novo

### Requirement: Próxima rodada sem link
Quem participa de um desafio já repetido MAY entrar na rodada seguinte sem o link, com as mesmas regras de liberação, prazo e vaga. Se o link da rodada seguinte foi trocado (inclusive por uma remoção), quem ainda não está nela MUST receber 404 e só entra pelo link novo.

#### Scenario: Entrar na próxima rodada
- **WHEN** um participante da rodada anterior toca em entrar na próxima e o link dela nunca foi trocado
- **THEN** ele entra sem precisar do link

#### Scenario: Link da próxima rodada trocado
- **WHEN** o link da rodada seguinte foi trocado e a pessoa ainda não está nela
- **THEN** a API responde 404

### Requirement: Meta do grupo
A meta do grupo SHALL ser 60% dos participantes vezes os dias, arredondada para cima, em inteiros, e MUST ser fixada quando a entrada fecha, depois do 3º dia.

#### Scenario: Cálculo da meta
- **WHEN** o desafio tem 5 pessoas e 21 dias
- **THEN** a meta é 63 dias ativos

#### Scenario: Meta fixada
- **WHEN** a entrada fecha
- **THEN** a meta não muda mais, mesmo que alguém saia

### Requirement: Feed e reações sem texto livre
Nenhuma tabela do grupo SHALL ter campo de texto livre. O feed SHALL mostrar no máximo as 30 marcações mais recentes.

#### Scenario: Feed com muitas marcações
- **WHEN** o desafio tem mais de 30 marcações
- **THEN** o feed mostra as 30 mais recentes, da mais recente para a mais antiga

#### Scenario: Tentativa de texto livre
- **WHEN** alguém tenta enviar um texto livre no desafio
- **THEN** a API não aceita campo de texto livre nesse desafio
