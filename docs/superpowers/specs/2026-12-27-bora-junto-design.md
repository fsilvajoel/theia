# Bora junto: desenho do MVP

Situação: aprovado pelo dono; as quatro entregas, a retrospectiva e a cobrança estão na `main`, com as flags desligadas. Onde o texto abaixo divergir da seção 14, vale a seção 14. Guia de ativação: [bora-junto.md](../../deploy/bora-junto.md).

Marcas usadas: **[Joel]** decisão dele; **[proposta]** escolha feita ao escrever, aberta a correção.

## 1. Intenção

A Tehia passa a vender **companhia para fazer as coisas**, e não organização. Lembrete, agenda e meta individual o Muse e outros já oferecem. O diferencial é um grupo pequeno, com começo e fim, que percebe quando você aparece, sem ver o que é só seu.

- **Para quem [Joel]:** público geral que quer apoio para manter uma atividade. TDAH não é o recorte do produto.
- **Por que alguém entra [proposta]:** um amigo chamou.
- **Por que alguém paga [proposta, a testar]:** quer criar e conduzir um desafio com a própria turma.

### Objetivos

1. Criar um desafio, chamar pessoas por link e acompanhar o grupo pela web.
2. Participar sem expor tarefa pessoal, em nenhum canal.
3. Reconhecer o dia de quem fez coisas importantes fora do desafio.
4. Funcionar por inteiro sem WhatsApp e sem Muse.

### Não objetivos

- Melhorar captura, lembretes, agenda ou sorteio de tarefa.
- Foto, texto livre, chat, vídeo ou voz.
- Desafio aberto a desconhecidos ou lista pública de desafios.
- Cobrança automática, assinatura, retrospectiva em imagem, app nas lojas.
- Desafios de empresas e criadores.
- Qualquer coisa de crise. A guarda existente fica como está.

### O que seria fracasso mesmo funcionando

- Alguém descobrir pela Tehia qual tarefa pessoal outra pessoa fez.
- Alguém se sentir cobrado ou exposto por um dia parado.
- O placar premiar quem cadastra muita tarefa fácil.

## 2. Regra central: dois espaços

| | Meu espaço | Desafio |
|---|---|---|
| Conteúdo | Todas as tarefas da pessoa | Só o assunto do desafio |
| Quem vê | Só ela | Só quem entrou no grupo |
| Padrão | Sempre privado | Só entra o que ela marcar ali |

**Assuntos públicos [Joel]:** estudos, leitura, idiomas, projeto pessoal e criação. A lista é fechada no código. Tudo fora dela é privado, e a Tehia **não classifica nem tenta adivinhar** o assunto de uma tarefa.

### Ponto e dia ativo [Joel]

| O que a pessoa fez no dia | Ponto no desafio | Dia ativo |
|---|---|---|
| Marcou o dia no desafio | 1 | Sim |
| Só concluiu tarefa privada (faxina, mudança) | 0 | Sim |
| As duas coisas | 1 | Sim, um só |
| Nada | 0 | Não |

- O ponto é no máximo 1 por pessoa, por desafio, por dia. **[proposta]**
- Marcar o dia vale ponto só naquele desafio e não dá pontos pessoais 1/3/5. **[proposta]**
- O dia segue o fuso da pessoa. Dá para marcar ou desfazer hoje e ontem. **[proposta]**
- Quem está em mais de um desafio tem o mesmo dia ativo contado em todos.

**Exemplo:** no sábado da mudança, Ana conclui "encaixotar cozinha" e não lê. Ela fica com 0 ponto naquele dia, sua sequência continua e o grupo ganha um dia ativo. Ninguém recebe aviso, assunto ou horário.

### O que o grupo vê

| Informação | Aparece? |
|---|---|
| Apelido e pontos no desafio | Sim |
| "Ana leu hoje" | Sim, só quando ela marca o dia no desafio |
| Total de dias ativos do grupo | Sim, um número só |
| Dia ativo de cada pessoa | Não, só para ela mesma |
| Tarefa privada: texto, assunto, horário, quantidade | Nunca |
| Quem não apareceu | Nunca |

**Contra pistas [proposta]:** o dia ativo que veio só de tarefa privada entra no total do grupo **no dia seguinte**. Se subisse na hora, sem ninguém no feed, o momento ficaria evidente.

**Limite conhecido:** em grupo muito pequeno, alguém pode comparar o total com o feed e deduzir que houve um dia ativo privado. Não dá para saber o que foi feito. Por isso o total só aparece com **4 ou mais participantes**; abaixo disso, o grupo vê apenas pontos e feed. **[proposta]** A tela de entrada explica isso em uma frase: "Suas tarefas pessoais nunca aparecem. Elas só ajudam o grupo a somar dias ativos."

## 3. Como o desafio funciona

1. **Criar:** a pessoa escolhe assunto, duração (7 ou 21 dias) e data de início.
2. **Nome automático:** "Leitura da Ana · 21 dias". Sem nome livre, para não expor nem exigir moderação. **[proposta]**
3. **Convidar:** link com token secreto. Antes de entrar, o visitante vê só assunto, duração e apelido de quem criou.
4. **Entrar:** até o 3º dia, de 2 a 10 pessoas por desafio. Quem entra depois do início não vê a contagem de dias perdidos. **[proposta]**
5. **Marcar o dia:** um toque. O feed usa frase pronta do assunto:
   - estudos: "Ana estudou hoje"
   - leitura: "Ana leu hoje"
   - idiomas: "Ana praticou um idioma hoje"
   - projeto pessoal: "Ana avançou no projeto hoje"
   - criação: "Ana criou algo hoje"
6. **Reagir:** um 👏 por pessoa em cada marcação.
7. **Encerrar:** ao fim, o grupo vê o resultado. Quem criou pode repetir com os mesmos convidados, e cada um aceita de novo.

**Placar [proposta]:** ordenado por pontos. Mostra os 3 primeiros e a linha da própria pessoa, sem número de posição quando ela está fora dos 3. Empates dividem a posição.

**Meta do grupo [proposta]:** 60% de participantes × dias, arredondada para cima e fixada quando a entrada fecha. Com 5 pessoas em 21 dias, são 63 dias ativos. Se não for atingida, a mensagem final fala do que o grupo somou.

**Sair:** a pessoa sai quando quiser; pontos, marcações e reações dela somem do grupo. O total do grupo não cai: os dias que ela já tinha somado ficam como um número sem ligação com a pessoa (o total continua visível só com 4 ou mais participantes). O dia ativo da própria pessoa também não se perde ao sair. Remover alguém e apagar a conta seguem a mesma regra no total. O dono pode remover alguém e trocar o link. Se o dono sair, passa a quem entrou primeiro; se não sobrar ninguém, o desafio é apagado.

**Quem some:** volta sem cobrança. As decisões anteriores do Joel seguem valendo: dias ativos são o número principal, sequência é bônus, festa curta em cada "Fiz" e especial nos marcos.

## 4. "Bora junto": 25 minutos com alguém

A pessoa abre uma sessão dentro de um desafio e escolhe como aparecer:

- **Neutra, o padrão:** "Ana está focando". Serve para qualquer tarefa privada.
- **Do assunto:** "Ana está lendo". Só com o assunto daquele desafio.

Os outros veem "Bora junto" e podem entrar até o fim. Todos terminam juntos, no horário da sessão. Só existe uma sessão aberta por desafio; quem toca em "Bora junto" entra nela. **[proposta]**

No fim, cada um responde em particular: **1. Fiz · 2. Avancei · 3. Travei**. O grupo não vê a resposta.

- "Fiz" torna o dia ativo, com a mesma regra de aparecer no total só no dia seguinte.
- Nenhuma sessão marca ponto sozinha. Após uma sessão do assunto, aparece o botão "Marcar o dia".
- A Tehia nunca mostra gente que não está lá. Sozinha, a pessoa vê "Você começou. Quem chegar entra com você."

**Aviso de sessão [proposta]:** quem quiser liga "me avise quando alguém começar". No máximo 1 aviso por dia, das 9h às 21h, desligável no próprio aviso. Vem desligado.

## 5. Web: o centro

**Entrada [proposta]:** link de uso único por e-mail, sem senha. Funciona sem telefone. Na primeira vez: 18 anos ou mais, termo de uso e apelido.

| Tela | O que faz |
|---|---|
| Entrar | Pede o e-mail e confirma o link |
| Início | Desafios ativos, botão de marcar o dia, dias ativos e tarefas de hoje |
| Meu espaço | Criar, concluir e descartar tarefas; selo fixo "Só você vê" |
| Criar desafio | Assunto, duração, início e link de convite |
| Convite | Resumo do desafio e botão de entrar |
| Desafio | Total do grupo, placar, feed, reações e "Bora junto" |
| Sessão | Relógio de 25 minutos, quem está e pergunta final |
| Conta | Apelido, canais ligados, avisos, sair e apagar tudo |

```
┌──────────────────────────────┐
│ Leitura da Ana · dia 6 de 21 │
│ 🔥 Grupo: 23 de 63 dias      │
│                              │
│ [ Li hoje ]  [ Bora junto ]  │
│                              │
│ 1. Ana   6                   │
│ 2. Léo   5                   │
│ 3. Rui   4                   │
│    Você  3                   │
│                              │
│ Ana leu hoje           👏 4  │
│ Léo está focando   [Entrar]  │
└──────────────────────────────┘
```

As telas são feitas primeiro para o celular. O feed e a sessão se atualizam por consulta a cada 15 segundos enquanto abertos; não há conexão permanente no MVP.

## 6. Canais

Todo canal chama as mesmas regras. Nenhum decide sozinho o que é público.

| Ação | Web | WhatsApp | Muse |
|---|---|---|---|
| Criar desafio, convidar, configurar | Sim | Não | Não |
| Marcar o dia | Sim | Comando DESAFIO | Ferramenta nova |
| Ver o grupo | Sim | Resumo curto | Ferramenta nova |
| Entrar em sessão | Sim | Link para a web | Link para a web |
| Concluir tarefa privada | Sim | FIZ | Já existe |

- **"Fiz" sozinho é sempre privado**, em qualquer canal.
- Com mais de um desafio, o WhatsApp pergunta em qual marcar, com 2 a 4 opções.
- **Muse:** `ver_desafios` e `marcar_desafio`. O retorno leva só apelidos, pontos e frases prontas. Os escopos atuais servem, mas o texto do aceite precisa citar os desafios.
- **Ligar o WhatsApp:** a web mostra um código, e a pessoa o envia à Tehia. Se já houver cadastro naquele telefone, a web pede confirmação e junta os dois numa conta só, mantendo o cadastro do WhatsApp. Se os dois estiverem no mesmo desafio, fica uma participação e um ponto por dia.

## 7. Encaixe no que existe

**Aproveitado:** apelidos, tarefas, conclusão e pontuação, consentimento, exclusão de dados, vínculo do Muse, fila e envio pelo WhatsApp, componentes visuais do portal.

**Pontos que exigem trabalho:**

1. **Identidade:** `usuarios` hoje exige canal e telefone. Passa a aceitar conta nascida na web, com e-mail e WhatsApp como formas de acesso à mesma pessoa.
2. **Login e API do portal:** não existem. O portal tem uma tela com dados de exemplo, e a ADR 0028 deixou login e API de fora. Uma ADR nova registra a mudança.
3. **Desafio separado de guilda:** o módulo novo é `desafios`. A guilda mede a meta diária sobre todas as tarefas da pessoa, inclusive as privadas, o que contraria a regra 2. `GUILDAS_ATIVAS` fica desligada, sem apagar código.
4. **Exposição na internet:** hoje o modelo de publicação libera poucas rotas. Portal e API novos precisam entrar nele.
5. **Textos do projeto:** `CLAUDE.md` e `openspec/config.yaml` ainda descrevem um produto para adultos com TDAH. Atualizar após a aprovação.
6. **Termo e privacidade:** incluir e-mail, grupos e o que os outros veem.

### Partes

| Parte | Responsabilidade |
|---|---|
| `modulos/contas` | E-mail, link de entrada, sessão web e ligação do WhatsApp |
| `modulos/desafios` | Desafio, participação, marcação, reação, placar e total do grupo |
| `modulos/salas` | Sessões de 25 minutos e presença |
| Consulta de dia ativo | Une conclusões, marcações e "Fiz" de sessão; responde só sim ou não por dia |
| `apps/api/web` | API do portal, autenticada |
| `portal` | Telas |

`desafios` e `salas` nunca leem tarefa: recebem apenas a resposta da consulta de dia ativo. O import-linter impõe essa fronteira.

### Dados novos

| Dado | Campos essenciais |
|---|---|
| Acesso | pessoa, tipo (e-mail ou WhatsApp), identificador único |
| Link de entrada e sessão web | resumo do segredo, validade, uso |
| Desafio | dono, assunto, duração, início, meta, resumo do token do convite |
| Participação | desafio, pessoa, entrada |
| Marcação | desafio, pessoa, dia; única por combinação |
| Reação | marcação, pessoa; única |
| Sessão e presença | desafio, modo, início, fim; pessoa e resposta particular |

Não há campo de texto livre em nenhuma tabela do grupo. Assim, vazamento por digitação não depende de filtro.

### Segurança

- Link de entrada: 15 minutos, uso único. Abrir o link mostra um botão de confirmar, para leitores automáticos de e-mail não o gastarem.
- A resposta ao pedir o link é igual, exista ou não a conta. Há limite por e-mail e por origem.
- Sessão em cookie `HttpOnly`, `Secure` e `SameSite=Lax`, com proteção contra envio forjado. Validade de 30 dias, revogável em Conta.
- Quem não participa recebe a mesma resposta para desafio alheio e desafio inexistente.
- E-mail, telefone, token e texto de tarefa não vão para os logs.
- Apagar a conta remove tudo, inclusive marcações, reações e sessões.

### Quando algo dá errado

- Toque repetido não duplica marcação, reação nem entrada.
- Sem internet, o botão volta ao estado anterior e oferece "Tentar de novo". A web nunca mostra como salvo o que não foi.
- WhatsApp fora do ar não impede nada na web.
- Se o e-mail não chegar, dá para pedir outro após 60 segundos; o anterior deixa de valer.

## 8. Abordagens consideradas

1. **Ampliar as guildas.** Aproveita mais código, mas a guilda pontua pela meta de tarefas privadas e só entra gente pelo WhatsApp. Descartada pela privacidade.
2. **Módulo de desafio próprio, com a web no centro.** Escolhida. Exige login e API, que o produto precisa ter de qualquer forma.
3. **Desafio só no WhatsApp, web depois.** Sairia mais rápido, mas contraria a web como centro e aumenta a dependência do canal não oficial.

Sobre tarefa privada, foram discutidas "não conta nada" e "conta como dia ativo". Joel escolheu **dia ativo sem ponto**, para reconhecer dias de faxina ou mudança.

## 9. Ordem de construção

Cada entrega fica atrás de flag, desligada por padrão.

0. **Base:** integrar as correções já prontas (`fix/meta-sim-e-digitos` e `fix/concluir-sem-horario`) e rodar todos os testes com as duas juntas.
1. **Conta na web:** identidade, login, apelido, apagar conta e Meu espaço.
2. **Desafio:** criar, convidar, entrar, marcar, dia ativo, placar, feed e reações. **Aqui já dá para testar com gente de verdade.**
3. **Bora junto:** sessões na web e pergunta final.
4. **Canais:** ligar WhatsApp, comando DESAFIO, avisos e ferramentas do Muse.

Retrospectiva e cobrança automática têm desenho próprio depois do teste.

## 10. Teste e cobrança

**Oferta a testar [proposta]:** participar é grátis. Criar o primeiro desafio também é grátis, com até 4 pessoas. Um desafio de até 10 pessoas custa R$ 29,90, pago por quem cria. No teste, o Pix é combinado à mão e o Joel libera o desafio por um comando de operação.

**Sinais para continuar [proposta], com 5 grupos convidados:**

- metade das pessoas ativa de novo no 3º dia;
- em 3 grupos, alguém convida uma pessoa que o Joel não chamou;
- 2 criadores pagam por um segundo desafio;
- ninguém relata se sentir exposto.

Os números são metas de partida, sem base estatística.

## 11. Como verificar

- **Privacidade:** para cada resposta do grupo na web, no WhatsApp e no Muse, um teste cria tarefa privada com texto marcador e confirma que texto, horário e quantidade não aparecem.
- **Regra do dia:** as quatro linhas da tabela de ponto e dia ativo, virada do dia por fuso, total só no dia seguinte e grupo com menos de 4.
- **Acesso:** quem não participa não lê, marca nem reage; link usado, vencido ou trocado não funciona.
- **Concorrência:** toques simultâneos e entrada na última vaga, com Postgres real.
- **Juntar contas:** sem perda de tarefa e sem ponto repetido.
- **Telas:** sem testes de componente nesta fase, conforme a prática atual; a lógica do portal tem teste, e o caminho entrar, criar, convidar e marcar é conferido no navegador.

## 12. Riscos

| Risco | Resposta |
|---|---|
| Grupo vazio ou parado | Entrada por amigos, duração curta e sessão sem horário marcado |
| Pouca gente ao mesmo tempo no "Bora junto" | Aviso opcional; medir quantas sessões têm 2 ou mais pessoas antes de ampliar |
| Marcar sem ter feito | Aceito: funciona na confiança entre conhecidos |
| Feed sem foto parecer frio | Reações e frases prontas primeiro; foto só se os grupos pedirem |
| Bloqueio do WhatsApp não oficial | Web completa sem ele; poucos avisos e só para quem ligou |

## 13. Fica com quem constrói

Nomes de rotas, desenho das tabelas, componentes das telas e provedor de e-mail, desde que barato, trocável por porta e sem receber conteúdo de tarefa. Contratar ou publicar em produção depende do ok do Joel.

## 14. Como ficou na implementação

Decisões tomadas ao construir (vieram dos planos de execução, removidos depois de entregues; o histórico do git os guarda).

### Conta

- `entrar` limita 5 envios por hora por e-mail (resposta 202 neutra) e 200 envios a cada 15 minutos no total (429). O teto de 10 por IP só vale com `WEB_CABECALHO_IP`. `confirmar` não tem teto global.
- Pedir outro link antes de 60 segundos: 202 neutro, sem envio.
- Conta nascida na web é uma linha de `usuarios` com `canal='web'` e `telefone` nulo.

### Desafio

- O token do convite é derivado do segredo, do id e da versão do convite: o dono pode rever o link e o banco guarda só o resumo. Remover alguém troca o link.
- O primeiro desafio é grátis uma vez por conta (`desafios_gratis`). Os seguintes nascem aguardando liberação; entrar antes dela responde 409 `aguardando_liberacao`. Se a liberação vier depois do início escolhido, ele começa no dia da liberação.
- O calendário do desafio segue o fuso de quem criou; o dia de cada marcação segue o fuso da pessoa. Os dias de quem entrou depois contam a partir da entrada.
- `dias_de_quem_saiu` guarda, sem ligação com a pessoa, o que quem saiu tinha somado. `dias_guardados` preserva as datas para a própria pessoa (apagar a conta remove).
- `POST /api/desafios/{id}/proxima` entra na rodada seguinte sem link; 404 se o link dela foi trocado.
- No Compose de produção, o portal só sobe com `COMPOSE_PROFILES=portal`.

### Sessão de 25 minutos

- Uma só sessão aberta por desafio; toques simultâneos dão uma sessão só. O tempo é contado pelo servidor.
- Só participantes de desafio liberado e em andamento veem e entram. Quem já está numa sessão que passa do último dia continua a vê-la até o fim.
- A resposta (Fiz, Avancei ou Travei) vale do fim da sessão até o fim do dia seguinte, uma vez só, e nunca chega ao grupo, nem como contagem, evento ou log.
- "Fiz" grava em `dias_guardados` o dia do **início** da sessão, no fuso da pessoa.
- Dá para "Sair" durante a sessão (sem pergunta final) e voltar; sessão vazia deixa de existir. Fechar a aba ou travar o celular não é sair.
- Aviso por e-mail: só com 5 minutos ou mais pela frente, das 9h às 21h (21:00 não) no fuso da pessoa, no máximo 1 por dia, sem apelido, com link de desligar que não exige login. Envio que falha não é repetido.
