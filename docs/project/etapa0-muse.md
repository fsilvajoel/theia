# Etapa 0: pesquisa do canal Muse e posicionamento

_Só pesquisa: sem contato com a Meta, sem cadastro, sem código. Marcas: [OFICIAL] página da Meta ou do portal de desenvolvedores, lida diretamente; [IMPRENSA] imprensa, blogs, fornecedores ou resumo de busca, não confirmado na fonte._

_Atualização: o conector foi implementado depois desta pesquisa e fica desligado por padrão. Ver [conector-muse.md](../conector-muse.md)._

## 1. Resumo executivo

- O Muse é o agente pessoal de IA da Meta, no Brasil desde 03/12/2026, para maiores de 18 anos, com conversa por app, muse.ai e também WhatsApp, Messenger e Instagram [OFICIAL].
- Existe um portal oficial de conectores (platform.muse.ai) com revisão funcional, de segurança e jurídica, e diretrizes públicas [OFICIAL]. Conector é a via natural para um terceiro entrar no Muse.
- O conector é "o Muse chama a Tehia" (o usuário pede, aprova, o Muse executa). Nada oficial diz que o parceiro pode mandar mensagem proativa pelo chat do Muse. Lembrete proativo da Tehia continuaria saindo pelo número da Tehia.
- Diretriz oficial: o conector precisa "completar a tarefa" e "agregar valor além do navegador". Isso favorece o enquadramento do Joel: a Tehia entra com o que o Muse não tem, não com lembrete genérico.
- A Meta não responde pedidos individuais de status e pode remover o conector a qualquer momento [IMPRENSA, via resumo das políticas]. Risco de dependência alto: o Muse deve ser um canal a mais, nunca o único.
- Não há regra oficial lida sobre dados de saúde em conectores. A "bateria do dia" é percepção do usuário, não dado de saúde (decisão do Joel): pode ir em qualquer canal, inclusive o Muse.
- Decisão do Joel: a Tehia é um motor com canais (app próprio, WhatsApp próprio e Muse). Validar rápido, com conector customizado antes do diretório oficial.
- Recomendação: a Tehia não compete em lembrete. Oferece o "motor de ritmo" (gamificação sem culpa, metas, guildas, bateria opcional) como conector de poucas ferramentas, e mantém o canal próprio.

## 2. Fontes

| Fonte | Marca | Uso |
|---|---|---|
| about.fb.com/br, "Muse chega ao Brasil" (dez/2026) | OFICIAL (lida) | disponibilidade, idade, superfícies, parceiros, privacidade |
| about.fb.com/br, "Conheça o Muse" (set/2026) | OFICIAL (só trecho de busca) | lançamento global |
| platform.muse.ai (landing) | OFICIAL (lida) | programa de conectores, 3 etapas de revisão |
| platform.muse.ai/docs (diretrizes) | OFICIAL (lida) | tool labels, permissões, revisão, termos |
| developers.facebook.com, política de AI Providers no WhatsApp Business Platform | OFICIAL (lida) | regra para IA geral na API, Brasil, cobrança |
| postfa.st, lista de conectores | IMPRENSA (fornecedor com conector em revisão; cita Ajuda e Termos da Meta) | prazos, verificação Persona, "Meta não revisa conectores customizados", sem taxa nos Termos |
| TechCrunch, Tecnoblog, Showmetech, InvestNews, Meio&Mensagem | IMPRENSA | lançamento, parceiros, política de chatbots |
| Composio, WhatsMCP, Automata | IMPRENSA (marketing) | conectar WhatsApp como conector customizado |
| eesel.ai, Digital Trends, Unite.ai, eMarketer | IMPRENSA | lembretes no Muse, leak de código do WhatsApp |
| Páginas de apps de TDAH (Tiimo, Habitica, Goblin Tools, Finch) | IMPRENSA / lojas | concorrentes |

Observação: os textos oficiais do about.fb.com vieram por busca e leitura parcial; a página inteira não foi aberta em todos os casos.

## 3. Respostas

### 3.1 O que é o Muse
- Agente pessoal de IA da Meta; disponível no Brasil desde 03/12/2026, em português, iOS, Android e muse.ai [OFICIAL].
- Idade: 18 anos ou mais [OFICIAL]. Gratuito "para a maioria das necessidades do dia a dia", com planos pagos sem preço divulgado [OFICIAL].
- Conversa também por WhatsApp, Facebook, Messenger e DMs do Instagram; cada superfície tem histórico próprio e o contexto segue para o app [OFICIAL].
- Faz tarefas longas com o app fechado e avisa quando algo muda ou precisa de aprovação; pede aprovação antes de ações sensíveis; credenciais ficam numa VM segura na nuvem [OFICIAL].
- Mais de 20 parceiros no lançamento (compras, viagens, beleza, carros, entretenimento), liberados aos poucos [OFICIAL]; nomes variam por fonte [IMPRENSA].
- Tecnoblog/Showmetech/InvestNews: cobertura de lançamento [IMPRENSA].

### 3.2 Programa para desenvolvedores
- Existe: portal "Muse Connector Platform" com 3 passos: descrever o produto, enviar para revisão ("funcional, segurança e jurídica", com teste ponta a ponta) e aparecer no diretório; editores escolhem destaque [OFICIAL].
- Diretrizes [OFICIAL]: concluir a tarefa iniciada; agregar valor além do navegador (leitura pura só vale se a informação é o resultado); ferramentas rotuladas Read, Write ou Sensitive write; escrita sensível pede aprovação a cada uso; OAuth com opção "somente leitura" quando possível; MCP ou endpoint com credenciais de teste sem SMS, link mágico nem MFA interativo; minimização, criptografia, isolamento por usuário e exclusão de dados; revisão em 3 etapas (risco, ferramentas, QA); "cumprir as diretrizes não garante aprovação".
- Não lido na fonte oficial: prazo de revisão, taxas e termos completos. A landing e as diretrizes não citam taxa [OFICIAL]; o blog PostFast diz que os Termos não citam taxa nem divisão de receita, que há verificação de empresa via Persona e questionário de tratamento de dados, e que o status só aparece no portal [IMPRENSA].
- Prazo: um fornecedor relata conector enviado em 19/09 ainda em revisão em 09/12 (cerca de 80 dias) [IMPRENSA, um caso].
- Conectores customizados criados pelo próprio usuário existem e a Meta diz que não os revisa [IMPRENSA, citando a Ajuda]. Serve para protótipo interno, não para distribuição.
- Elegibilidade no Brasil e para empresa brasileira: não confirmada.

### 3.3 Política do WhatsApp Business e assistentes de terceiros
- Desde 15/01/2026 os Termos do WhatsApp restringem "provedores de IA" a oferecer assistentes de uso geral na Business Platform, salvo onde a Meta é obrigada por lei; no Brasil a Meta permite e cobra mensagens de serviço desses provedores [OFICIAL].
- Isso não atinge a Tehia como produto de nicho (secretária de tarefas), nem o caminho do conector, porque no conector a conversa é do Muse, não da API da Tehia. Mas a Tehia pode ser lida como "assistente geral" se crescer demais; ponto de atenção jurídico [H].
- Quem é o titular da conversa: no canal Muse, o Muse (Meta) conversa com o usuário; a Tehia só recebe chamadas de ferramenta [H, coerente com o desenho de conectores]. Mensagem proativa pelo Muse: não há documentação; um leak de código do WhatsApp sugere recursos futuros do Muse, não confirmado [IMPRENSA].
- Mensagem proativa da Tehia continua sob as regras normais da WhatsApp Business: janela de 24 horas e templates fora dela [OFICIAL, regra geral da plataforma citada na página de AI Providers].
- Resumo de busca: o Muse no WhatsApp não usa a Business API [IMPRENSA, TechCrunch]. Não confirmado.

### 3.4 Limites, custo, janela, consentimento, LGPD
- Custo para parceiro de conector: nenhuma taxa nas fontes oficiais lidas; Termos completos não lidos [OFICIAL parcial].
- Limites de uso do Muse: gratuito com limite semanal e planos pagos [IMPRENSA/OFICIAL parcial]; números não divulgados.
- Janela de 24 horas e mensagens de serviço: valem para a API da Tehia, não para o Muse [OFICIAL].
- Consentimento: no Muse, o usuário autoriza o conector (OAuth) e aprova ações; a Tehia ainda precisa de consentimento próprio (LGPD) para tratar dados e para a bateria.
- LGPD: a Tehia seria operadora/controladora conforme o dado; o Muse (Meta) é outro controlador do conteúdo da conversa. Necessário mapear fluxo, base legal, retenção e subprocessadores, e atualizar a política de privacidade. Não é parecer jurídico.
- Idade: Muse 18+, coerente com o público adulto da Tehia.

### 3.5 Concorrentes e alternativas

Ver tabela na seção 4.

### 3.6 O que o Muse oferece e o que a Tehia precisaria oferecer
O Muse já traz (acesso parceiro a elas: só indireto, via o próprio Muse chamar a Tehia):
- Entendimento de texto e áudio, linguagem natural e tarefas longas [OFICIAL: tarefas e linguagem; transcrição de áudio no WhatsApp não confirmada como capacidade exposta a conectores].
- Lembretes e acompanhamento de tarefas [IMPRENSA: lembretes em Messenger e Facebook; no WhatsApp não confirmado].
- Um conector não recebe o áudio nem a transcrição "pronta" por contrato conhecido; recebe os argumentos que o Muse decide passar à ferramenta [H].

O que a Tehia precisaria entregar como diferencial (não depende do Muse):
- Gamificação sem culpa (pontos, sequências com perdão, recompensa por retomar).
- "Bateria do dia" (opcional, consentimento, flag) e ritmo adaptado; pode ir em qualquer canal, inclusive o Muse (decisão do Joel).
- Metas e quebra de tarefas, e rede de guildas (social) no app da Tehia.
- Estado e histórico próprios: o Muse "esquece" por superfície; a Tehia é a memória estruturada de tarefas e progresso.

Pontos de atrito:
- Gamificação é motivacional e continua; o fluxo de conector é "usuário pede, Muse executa". Para a gamificação funcionar dentro do Muse, a Tehia precisa devolver texto curto de progresso a cada chamada (por exemplo "feito, 4 dias seguidos") e o app da Tehia vira o lugar do painel, da guilda e da bateria.
- "Add value beyond the browser": uma ferramenta que só cria tarefa pode ser reprovada, porque o Muse já faz. Uma ferramenta que registra conclusão, dá XP, mostra progresso e sugere o próximo passo curto tem argumento melhor.

## 4. Concorrentes e alternativas

| Produto | O que faz | Canal | Onde a Tehia pode diferir |
|---|---|---|---|
| Muse (Meta) | Agente geral, tarefas, lembretes, compras, reservas | App, WhatsApp, Messenger, Instagram | Não competir; usar como canal |
| Meta AI no WhatsApp | Assistente geral | WhatsApp | Idem |
| Tiimo | Planner visual com timers para TDAH/autismo | App | Conversa natural, captura rápida por mensagem, sem app novo no dia a dia |
| Habitica | Tarefas como RPG, guildas | App/web | Tom sem culpa (Habitica pune); captura por WhatsApp |
| Finch | Pet de autocuidado, hábitos leves | App | Foco em tarefas e compromissos, não só humor |
| Goblin Tools | Quebra tarefa em passos com IA | Web/app pago | Ligação entre quebrar e lembrar e recompensar |
| Assistentes de lembrete no WhatsApp (bots de nicho, não pesquisados um a um) | Lembretes por mensagem | WhatsApp | Gamificação, ritmo, metas, tom para TDAH |

Conclusão: lembrete e agenda no WhatsApp já são commodity e o Muse tende a ganhar. Há espaço em "ritmo sem culpa + recompensa + comunidade" para adultos com TDAH, que nenhum dos acima combina com captura conversacional. Concorrentes de bots WhatsApp de nicho no Brasil não foram levantados e valem uma checagem.

## 5. Recomendação de posicionamento

1. Tehia deixa de se vender como "quem lembra". Vende "quem faz você voltar sem culpa": gamificação, metas, guildas e ritmo.
2. Muse é canal de consumo, não substituto: a pessoa fala com o Muse, e o Muse chama poucas ferramentas da Tehia (registrar conclusão/ganhar progresso, ver meu progresso, próxima ação curta, entrar/ver guilda resumo). Lembretes de tarefas o Muse faz; a Tehia só se ligaria a eles.
3. App e canal próprio da Tehia continuam como fonte da verdade e lugar do social. A bateria pode aparecer em qualquer canal. Feature atrás de flag, desligável.

Opções que o PRD pode detalhar depois:
- A) Conector de gamificação sobre o Muse (recomendada para explorar): poucas ferramentas, progresso e recompensa.
- B) Só app próprio + Muse como "link de entrada" (deep link), sem conector: menor risco, menor alcance.
- C) Manter o bot atual como canal principal e usar o Muse só como protótipo via conector customizado (sem revisão da Meta): rápido para validar, sem distribuição.

## 6. O que ainda não se sabe e como verificar

| Dúvida | Como verificar |
|---|---|
| Empresa brasileira pode enviar conector? Prazo e critérios reais | Ler Termos e Políticas completos em platform.muse.ai (sem cadastro, se abrir); depois decisão do Joel sobre iniciar o cadastro |
| Termos oficiais: taxa, divisão, remoção | Ler os Termos de Conector na íntegra |
| Conector pode devolver conteúdo que enfatize gamificação, ou o Muse resume tudo? | Teste com conector customizado próprio (Etapa 1, sem revisão da Meta) |
| O conector recebe áudio ou texto? Identificador do usuário estável? | Diretrizes e docs técnicas do MCP; teste |
| Alguma restrição a saúde/bem-estar | Políticas de conteúdo do conector; consulta jurídica |
| Muse envia lembrete proativo no WhatsApp? A Tehia pode disparar via Muse? | Docs do Muse; teste real do Joel como usuário comum |
| Muse no WhatsApp usa a Business API (impacta política)? | Confirmar em fonte oficial |
| Tehia pode ser classificada como assistente geral na API? | Revisão jurídica da política de AI Providers |
| Concorrentes de nicho no Brasil | Pesquisa de mercado dedicada |
| LGPD: papéis, base legal, retenção, subprocessadores | Parecer jurídico |

## 7. Decisões do Joel

1. **Tehia como motor com canais.** O app próprio é o centro; o WhatsApp (via Muse ou próprio) é canal. Pendente: até quando o bot Evolution continua.
2. **Validar rápido.** Primeiro o conector customizado (sem revisão da Meta); o diretório oficial fica para depois.
3. **Bateria do dia não é dado de saúde.** É percepção do usuário e pode ir em qualquer canal, inclusive o Muse.
4. **Gamificação e guildas** entram nos próximos PRs.
5. **Há CNPJ e conta de empresa verificável.**
6. **Sem parecer jurídico por enquanto.**
