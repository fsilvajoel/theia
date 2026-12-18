# Cards técnicos — Desafio 21 dias (P0–P3)

_Planejamento original, já executado: os cards de pontuação, cards compartilháveis, guildas e bateria estão na `main` (ondas 1 a 7); planos e oferta (P3) ficaram fora desta entrega. Estado atual: `docs/project/project-status.md` e `docs/project/catalogo.md`. Fonte de produto: `openspec/changes/desafio-ano-novo-2027/`; decisões e cronograma: `docs/etapa8_implementacaoMVP.md`. Cada card é uma entrega vertical, não uma autorização para alterar contratos ainda propostos._

## Como usar esta fila

- Os cards abaixo detalham pontuação, desafio, convites, cards compartilháveis, guildas e planos. Não repetem as frentes MC (motor) e FL (fluxos): dependem dos contratos e fluxos que essas frentes entregam.
- Um agente pega um card por vez, confirma o DoR, implementa, roda os gates e abre PR com o ID no título. O PR declara dependências, migrações e arquivos alterados.
- No máximo 4 agentes trabalham simultaneamente. Migrações e testes que usam o mesmo Postgres são integrados/validados um de cada vez; antes de integrar uma revisão Alembic, atualize-a sobre o head já integrado e rode `alembic heads`.
- Não editar os mesmos arquivos em cards concorrentes. Interfaces compartilhadas (porta, DTO, ação de conversa, textos e tabela de configuração) são acordadas e integradas antes de os consumidores começarem.
- Nenhum card muda `openspec` aprovado, texto de produto, preço ou consentimento por inferência. Dúvida que altere comportamento ou dado pede decisão do Joel antes de ativar a flag.

## Definition of Ready (DoR) comum

Um card só sai de **pendente** quando:

- [ ] A spec OpenSpec citada no card está aprovada, ou o aceite do card está explicitamente limitado ao que já foi aprovado.
- [ ] Dependências estão integradas e verdes; portas, DTOs, eventos, estados e chaves de texto necessários têm contrato versionado.
- [ ] A lista de arquivos é exclusiva ou os pontos de integração compartilhados foram combinados. Há um dono identificado para cada migração.
- [ ] O fuso, a origem do relógio, os limites de idempotência e a política de dados necessários estão definidos no card; não há decisão de produto escondida.
- [ ] O agente confirmou a documentação técnica Context7 indicada em “Referências técnicas”, usando a versão compatível com `pyproject.toml`; divergência de versão/API é registrada no PR, não resolvida por suposição.
- [ ] Há ambiente local e instruções para executar os testes indicados. Segredos, dados de produção e números reais não são necessários.

## Definition of Done (DoD) comum

- [ ] O caminho do usuário está implementado de ponta a ponta dentro do escopo, incluindo erros, expiração, repetição e idempotência descritos no aceite.
- [ ] Domínio usa `dataclasses`/`Protocol`, `Resultado` para erros esperados, UTC e `RelogioPort`; adaptadores e I/O permanecem nas fronteiras existentes.
- [ ] Migrações são aditivas, com `upgrade` e `downgrade` reais; constraints/indexes refletem as invariantes e os testes validam Postgres real.
- [ ] Testes unitários cobrem regras e bordas; integração cobre persistência/fila quando indicada; contrato de porta é executado contra fake e adaptador.
- [ ] Textos passam pelas chaves `pt_br.toml`, são curtos, acolhedores, sem culpa ou interpretação clínica; logs usam campos permitidos e não contêm telefone, texto, bateria ou token.
- [ ] `make verificar`, gates específicos e `uv run lint-imports` passam; não há `Any`, `type: ignore`, `noqa` de conveniência nem mudança de configuração para contornar falhas.
- [ ] PR contém evidência dos comandos, diff limitado ao card, migração revisada e instrução de ativação/rollback da flag. A flag fica desligada até aceite operacional.

## Fila de cards

| ID | Entrega | Onda | Depende de | Paralelismo |
|---|---|---|---|---|
| TD-01 | Peso da tarefa e livro-razão de pontos | P0 | Base, FL captura/lembrete, MC eventos | Onda A |
| TD-02 | Meta, fechamento, sequência e resumo diário | P0 | TD-01, MC proativo/fila | Onda B |
| TD-03 | Bateria opcional do dia | P1 | TD-02, consentimento e flag | Onda B; código isolado |
| TD-04 | Turma, fila de espera e calendário | P0 | Base de usuários/onboarding | Onda A |
| TD-05 | Convite e cutucada atribuída | P0 | TD-04, identidade e CanalPort | Onda B |
| TD-06 | Cards de retrospectiva dos dias 7 e 21 | P1/P3 | TD-01, TD-02, assets da marca | Onda B |
| TD-07 | Apelidos e ciclo de vida das guildas | P2 | TD-04, TD-05, calendário | Onda C |
| TD-08 | Ranking e página pública da guilda | P2 | TD-07, TD-01/02 | Onda D |
| TD-09 | Planos, autorização de recursos e oferta | P3 | captura/lembretes, calendário, TD-06 | Onda C |
| TD-10 | Ensaio acelerado e métrica de convite | P0 + gate final | TD-01/02/04/05 para ensaio P0; TD-01–09 para jornada completa | Onda E |

Onda A pode ser executada em paralelo depois que as portas da base estiverem integradas. Onda B inicia após os pré-requisitos individuais; TD-03 pode ser desenvolvido isoladamente, mas só é ativado após TD-02. Onda C depende das tabelas de turma e calendário. TD-08 e TD-10 são gates de integração e não devem concorrer entre si na validação com banco.

---

## TD-01 — Peso da tarefa e livro-razão de pontos

**Referências:** OpenSpec `pontuacao-tarefas` requisitos “Peso das tarefas em escala fixa” e “Pontos ao concluir”; tarefas 4.1–4.3.  
**Objetivo:** atribuir peso 1, 3 ou 5 à tarefa, permitir correção e somar seus pontos uma única vez quando a pessoa concluir a tarefa.

**História:** como participante, quero confirmar ou ajustar o peso sugerido e ver meu progresso quando concluo uma tarefa, sem que uma resposta repetida conte duas vezes.

**Escopo e arquivos esperados**
- `src/tehia/modulos/captura/tarefa/{dominio,casos_de_uso,providers,infra}/...`: peso obrigatório 1/3/5 e alteração validada, sem acoplar o agregado a pontos.
- `src/tehia/modulos/pontuacao/{ponto_evento,dia}/...`: agregado/livro-razão para registrar pontos por tarefa e consultar totais diários.
- `migrations/versions/<rev>_pontuacao.py`; `tests/unit/captura/`, `tests/unit/pontuacao/`, `tests/integracao/pontuacao/`, `tests/contrato/`.
- A composição coordena os casos de uso via portas/consultas. Não importar diretamente entre `captura`, `lembretes` e `pontuacao`; registrar evento de conclusão e consultar o necessário pela interface do módulo dono.

**Dependências:** base W0–W1; persistência de tarefa e fluxo de confirmação da frente FL; evento/entrada de “Fiz” e idempotência do motor. Sem dependência de IA adicional: o peso proposto vem da saída validada da captura e deve sempre ser confirmado/corrigível.

**Estado:** domínio do peso e caso de uso de conclusão/pontuação estão parcialmente implementados, com validação de dono, estado e peso persistido. A conexão ao fluxo real de captura e à resposta “Fiz” continua pendente das frentes FL/MC; não considerar o card pronto nem concluído.

**DoR específico**
- [ ] `tarefas` existe e sua propriedade `peso` não está sendo implementada em paralelo por FL; combinar uma única alteração de schema/caso de uso.
- [ ] Contrato da resposta “Fiz” identifica a tarefa e a data local sem enviar texto de tarefa para logs.
- [x] A tabela de eventos de pontuação tem uma chave única por tarefa concluída; o peso registrado é um snapshot e alteração posterior não reescreve pontos já lançados.

**Aceite**
- Captura aceita somente 1, 3 ou 5; valor ausente usa a proposta da captura e valor fora da escala retorna erro de domínio, sem arredondamento.
- A pessoa pode corrigir o peso antes de confirmar a tarefa e depois por comando/fluxo previsto; a alteração fica visível ao caso de uso de pontuação.
- Ao concluir tarefa de peso 3, registra +3 no dia local da conclusão. Duas mensagens “Fiz” (mesmo ID externo ou IDs diferentes) para a mesma tarefa produzem um único lançamento.
- Tarefa já concluída, removida ou pertencente a outro usuário não cria pontos; a resposta explica o estado sem expor dados de terceiros.
- Consulta do progresso retorna pontos e meta como dados simples; nenhuma consulta de pontuação lê texto de tarefa.

**DoD específico**
- `uv run pytest tests/unit/captura tests/unit/pontuacao -q`
- `docker compose -f compose.dev.yml up -d --wait postgres && uv run pytest -m integracao tests/integracao/pontuacao -q`
- Teste de contrato valida fake e adaptador; `alembic upgrade heads`, `alembic check`, downgrade e novo upgrade passam.

---

## TD-02 — Meta, fechamento do dia, sequência e resumo

**Referências:** OpenSpec `pontuacao-tarefas`; tarefas 4.4, 4.6–4.8.  
**Objetivo:** calcular a meta sugerida, fechar o dia no fuso da pessoa, aplicar coringa/resgate e enviar o resumo noturno de até três linhas.

**História:** como participante, quero uma meta realista e um fechamento acolhedor, com sequência que tolera um dia difícil e resumo que me diga o que ficou para depois.

**Escopo e arquivos esperados**
- `src/tehia/modulos/pontuacao/{dominio,casos_de_uso,providers,infra}/...`: funções puras `sugerir_meta` e `fechar_dia`, além da persistência de dia/sequência.
- `src/tehia/apps/worker/tarefas.py` e composição do worker: job de fechamento; textos `pontuacao.*` em `pt_br.toml`.
- `migrations/versions/<rev>_dias_sequencias.py`; `tests/unit/pontuacao/`, `tests/integracao/pontuacao/`, `tests/unit/worker/`.
- Não implementar a coleta da bateria aqui; TD-03 injeta um fator opcional. Sem fator, a sugestão usa apenas histórico.

**Dependências:** TD-01; `RelogioPort`, `dia_local`, identidade com fuso e `FilaPort`/entrada proativa (MC/FL). A tarefa de fechamento é entregue depois do commit e pode ser reexecutada sem duplicar envio ou coringa.

**DoR específico**
- [ ] Contratos de dia local, sequência e evento proativo estão integrados; sem regra concorrente de `fechar_dia`.
- [ ] Cron de fechamento é parametrizável para teste e a chave de idempotência do dia está definida por usuário + data local.
- [ ] O resumo não depende de bateria, texto livre, diagnóstico nem classificação por IA.

**Aceite**
- Sem histórico, sugere 10; com histórico, usa média dos últimos 7 dias, arredonda conforme regra de produto e nunca sugere menos que 3. Uma bateria só altera o fator por chamada opcional de TD-03.
- `fechar_dia` conta “na meta” somente quando pontos >= meta; aplica no máximo um coringa semanal conforme semana local e abre resgate quando a sequência quebra.
- Resgate é válido no dia seguinte à quebra, exige conclusão de tarefa de peso >= 3 e só restaura uma vez em qualquer janela móvel de 7 dias; tentativas repetidas são idempotentes.
- Fechamento e resumo às 23h55 no fuso do usuário, incluindo falha/retry e usuário sem atividade. O texto informa pontos/meta, tarefas que ficam para amanhã e “dia N de 21”, em no máximo 3 linhas e sem linguagem de culpa.
- Reexecução do mesmo job não consome novo coringa/resgate e não envia um segundo resumo. Horário inexistente/ambíguo por mudança de fuso não causa processamento duplicado.

**DoD específico**
- `uv run pytest tests/unit/pontuacao -q` com tabela cobrindo 14 dias, limites de 7 dias e bordas da sequência.
- `uv run pytest tests/unit/worker -q` e integração com Postgres para idempotência e persistência.
- Teste do cron usa fuso explícito e `RelogioPort`; não usa `datetime.now()` direto em domínio.
- Migração reversível e gates comuns verdes.

---

## TD-03 — Bateria opcional do dia

**Referências:** OpenSpec `pontuacao-tarefas` requisito “Bateria do dia”; tarefa 4.5; decisão de produto: P1, flag `bateria_ativa`.  
**Objetivo:** permitir que a pessoa opte por informar bateria baixa/média/cheia para calibrar a meta, sem transformar a resposta em avaliação clínica.

**História:** como participante que autorizou essa pergunta, quero poder responder ou pular e receber uma meta mais leve/pesada conforme minha escolha.

**Escopo e arquivos esperados**
- `src/tehia/modulos/pontuacao/...`: VO/enum limitada a `baixa|media|cheia`, registro do consentimento específico e aplicação do fator 0,6/1,0/1,1 na sugestão.
- Fluxo de check-in e textos `checkin.bateria.*` em `pt_br.toml`; chave de configuração `bateria_ativa`, desligada por padrão.
- Migração somente se o modelo `dias` ainda não comportar valor nulo; testes unitários e de integração em `tests/unit/pontuacao/` e `tests/integracao/pontuacao/`.

**Dependências:** TD-02; fluxo de check-in, consentimento e `ConfiguracaoPort` da base. A feature não altera o detector de crise nem o resumo.

**DoR específico**
- [ ] Texto/escopo do consentimento de um toque foi aprovado pelo responsável de produto e está separado de outros consentimentos.
- [ ] `bateria_ativa` pode ser desligada sem deploy e começa `false`; histórico e default do usuário sem consentimento estão definidos como `None`.
- [ ] O agente conhece as regras de retenção/exclusão acordadas no termo; não decide retenção por conta própria.

**Aceite**
- Com flag desligada ou sem consentimento, a pergunta não aparece, nenhum valor é gravado e a meta continua baseada apenas no histórico.
- Com flag ligada, a pergunta oferece “baixa”, “média”, “cheia” e “pular”; pular não grava dado.
- Respostas válidas influenciam somente a meta sugerida (multiplicadores 0,6/1,0/1,1, mínimo 3); texto livre inválido não é interpretado por IA nem convertido em valor.
- Nenhum fluxo comenta sobre diagnóstico, saúde, desempenho ou padrão de respostas; bateria não entra em logs, ranking, convite ou card compartilhável.
- Ação de revogar o consentimento interrompe perguntas futuras e aplica a política de eliminação aprovada aos valores persistidos.

**DoD específico**
- `uv run pytest tests/unit/pontuacao -q` cobre flag, consentimento ausente/revogado, pular e os três valores.
- Integração confirma persistência nula e apagamento/anonimização de acordo com política aprovada.
- Verificação manual do pacote de textos e testes de que nenhum dado de bateria sai em eventos/logs; gates comuns verdes.

---

## TD-04 — Turma, fila de espera e calendário

**Referências:** OpenSpec `desafio-21-dias`; tarefas 5.1–5.3.  
**Objetivo:** admitir pessoas por opt-in, limitar vagas e entradas diárias de onboarding, registrar espera e calcular o dia do desafio.

**História:** como participante, quero saber se entrei na turma, quando começa meu onboarding e em qual dia do desafio estou.

**Escopo e arquivos esperados**
- `src/tehia/modulos/desafio/{turma,fila_espera}/...` (domínio, casos de uso, Protocols, infraestrutura e DTOs).
- `migrations/versions/<rev>_desafio_turmas.py`, textos `desafio.*`, integração com início do onboarding através de porta.
- `tests/unit/desafio/`, `tests/contrato/`, `tests/integracao/desafio/`; novo módulo incluído nos contratos do import-linter.

**Dependências:** identidade e onboarding da frente FL; `RelogioPort`, `ConfiguracaoPort`, transação SQLAlchemy e comando de roteamento. Não inclui envio de cutucadas nem guildas.

**DoR específico**
- [ ] Turma 1 configurada para início no dia 1 do Desafio, 150 vagas e limite diário de onboarding acordado/configurável; não hard-code em fluxo.
- [ ] Política de “inscrito” versus “onboarding iniciado/concluído” e idempotência da primeira mensagem estão documentadas.
- [ ] A operação concorrente de duas inscrições na última vaga está protegida no banco (constraint/locking), não apenas em validação Python.

**Aceite**
- A primeira mensagem da pessoa inicia inscrição e onboarding somente uma vez; nenhuma mensagem proativa é enviada a quem não iniciou conversa.
- Ao atingir 150 vagas, inscrição não excede o limite e a pessoa é registrada uma vez na fila de espera com resposta neutra.
- Quando o limite diário de onboarding foi atingido, a pessoa é marcada para início no dia seguinte e recebe texto explicativo.
- Com limite configurado em 30, a 31ª pessoa do mesmo dia não inicia onboarding antes do dia seguinte; concorrência não ultrapassa o limite.
- Cálculo do dia usa calendário/fuso da turma e retorna “dia 1 de 21” no início, “dia 21 de 21” no fim e não oferece dia 0 ou 22.
- Turma, vagas, início e limite são configuráveis sem alterar regra no código; dados pessoais mínimos e sem telefones em logs.

**DoD específico**
- `uv run pytest tests/unit/desafio -q` cobre concorrência lógica, lotação, fila, duplicidade e bordas do calendário.
- `uv run pytest tests/contrato -q` para porta; `uv run pytest -m integracao tests/integracao/desafio -q` contra Postgres real.
- Migração tem índices/constraints e downgrade; gates comuns verdes.

---

## TD-05 — Convite e cutucada atribuída

**Referências:** OpenSpec `cutucada`; tarefas 6.1–6.3 e métrica 10.2.  
**Objetivo:** gerar convite com código atribuível e texto pronto para a própria pessoa compartilhar; nunca enviar mensagem a não usuário.

**História:** como participante, quero convidar um amigo pelo meu WhatsApp e saber que a entrada veio do meu convite, sem a Tehia contatar meu amigo.

**Escopo e arquivos esperados**
- `src/tehia/modulos/cutucada/{convite,casos_de_uso,providers,infra}/...`; `migrations/versions/<rev>_convites.py`.
- Textos `cutucada.*` em `pt_br.toml`; link `wa.me` codificado; flags via `ConfiguracaoPort`.
- `tests/unit/cutucada/`, `tests/integracao/cutucada/`, contrato da porta e extensão de fluxo da conversa sob controle da frente FL/MC.

**Dependências:** TD-04 (admissão e atribuição); identidade, entrada `ENTRAR <codigo>`, `CanalPort` e mensagens via fluxo registrado. Não requer nem implementa envio outbound para destinatário que nunca optou.

**DoR específico**
- [ ] Número/link público da Tehia é configuração operacional, não valor de teste em produção.
- [ ] Os três tipos de cutucada (desafio, guilda, incentivo) têm dono do texto e contrato de dados; guilda pode permanecer indisponível até TD-07.
- [ ] Flag de cutucada tem default desligado até o aceite operacional e link fixo `wa.me` de reserva está documentado.

**Aceite**
- Código tem exatamente 6 caracteres do alfabeto base32 aprovado sem caracteres ambíguos; colisões são tratadas por retry limitado e não retornam sucesso falso.
- `https://wa.me/?text=...` e `https://wa.me/<numero>?text=ENTRAR%20<codigo>` codificam corretamente espaços, acentos e caracteres reservados.
- Pedido “manda você para X” não produz chamada de envio: a Tehia devolve o link para a própria pessoa escolher contato e enviar.
- Entrada com código é validada, vinculada ao convidador uma única vez e continua sujeita a opt-in, vaga e onboarding; código inválido/expirado retorna resposta neutra.
- Conteúdo não inclui dado de saúde, tarefa ou contato do convidado; logs não incluem código completo nem telefone.

**DoD específico**
- `uv run pytest tests/unit/cutucada -q` cobre alfabeto, colisão, encoding, links e textos proibidos.
- `uv run pytest -m integracao tests/integracao/cutucada -q` cobre atribuição idempotente e regras da turma.
- Teste de ponta a ponta simulado prova ausência de chamadas ao canal para o não usuário; gates comuns verdes.

---

## TD-06 — Cards de retrospectiva dos dias 7 e 21

**Referências:** OpenSpec `cards-compartilhaveis`; tarefas 7.1–7.2 e marco do dia 21 em `desafio-21-dias`.  
**Objetivo:** gerar em memória uma retrospectiva vertical e enviá-la nos marcos, sem persistir a imagem nem incluir dados sensíveis.

**História:** como participante, quero receber um card bonito com meus números agregados, inclusive quando tive poucos dias na meta, para compartilhar se eu quiser.

**Escopo e arquivos esperados**
- `src/tehia/modulos/cards/{dominio,casos_de_uso,providers}/...` para conteúdo agregado; renderer Pillow e adaptador em `src/tehia/adaptadores/cards/`.
- Templates/fontes licenciados de `docs/marca/`; serialização em `BytesIO`; integração com porta do canal que aceite mídia, solicitada como contrato antes de implementar o adaptador.
- `tests/unit/cards/`, teste de contrato de mídia, `tests/integracao/cards/`; chaves `cards_ativos` e templates de texto.

**Dependências:** consultas agregadas de TD-01/02; TD-05 para a cutucada compartilhável; TD-07 se o apelido for mostrado (sem apelido, card sem identificador); `CanalPort` com envio de mídia; conteúdo da marca aprovado. A geração do dia 21 reutiliza o renderer do dia 7.

**DoR específico**
- [ ] Dimensões 1080×1920, lista dos campos permitidos e assets/fonts aprovados estão versionados; licenças de fonte registradas.
- [ ] Contrato de `enviar_midia` tem tamanho máximo, MIME type, destino e sem persistência. Se ainda não existe, a extensão da porta é acordada antes de iniciar os consumidores.
- [ ] Há query que entrega apenas estatísticas agregadas; renderer não recebe tarefa, nome legal, telefone, bateria ou texto de conversa.

**Aceite**
- Produz PNG 1080×1920 em buffer em memória e buffer pode ser lido do início; imagem válida e não vazia.
- Dia 7 inclui estatísticas dos dias 1–7; dia 21 inclui dias 1–21. Regerar com os mesmos dados produz conteúdo equivalente.
- Conteúdo permitido: tarefas concluídas em contagem, dias na meta, maior sequência, dia do desafio e apelido opcional. Não exibe nome real, telefone, texto de tarefa, saúde, comparação negativa ou tarefa faltante. A bateria do dia fica fora do card por decisão de produto, não por ser dado de saúde.
- Pouca atividade resulta em mensagem acolhedora sem culpa; ausência de apelido não bloqueia a geração.
- No marco do dia 7, a imagem é acompanhada de cutucada/link compartilhável pronto; no dia 21, segue o fluxo de oferta separado do TD-09. Quem envia o convite é sempre a pessoa.
- Envio ocorre uma vez por usuário/marco, respeita flag/consentimento/canal; imagem não é gravada em disco ou storage permanente e falha de envio é observável e recuperável.

**DoD específico**
- `uv run pytest tests/unit/cards -q` valida tamanho, formato, conteúdo permitido/proibido, buffer e caso de baixa atividade.
- Teste de contrato valida `CanalPort` para mídia; integração prova idempotência de envio/regeneração sem armazenamento persistente.
- Dependência Pillow só é adicionada ao grupo/deps após confirmação de uso e lock; gates comuns verdes.

---

## TD-07 — Apelidos e ciclo de vida das guildas

**Referências:** OpenSpec `guildas`; tarefas 8.1–8.3 e 8.7–8.8.  
**Objetivo:** permitir criar, entrar, sair e apagar guildas com limites de membros e apelido único, respeitando o desbloqueio no dia 8.

**História:** como participante, quero formar uma guilda pequena com amigos e aparecer só por apelido.

**Escopo e arquivos esperados**
- `src/tehia/modulos/guildas/{apelido,guilda,membro}/...`; migração `migrations/versions/<rev>_guildas.py`.
- Fluxos de conversa para definir apelido, criar, entrar por código, sair e listar; textos `guildas.*`; hooks de APAGAR integrados com caso de uso via interface.
- `tests/unit/guildas/`, `tests/contrato/`, `tests/integracao/guildas/`; novo módulo adicionado ao import-linter.

**Dependências:** TD-04 (dia do desafio e status de participante), TD-05 para gerar o link/cutucada de guilda; motor MC/fluxos FL. Consultas e comandos permanecem em módulos próprios, sem import direto entre módulos.

**DoR específico**
- [ ] Contratos de código de guilda, limite 30 membros, limite 3 guildas por pessoa e saída voluntária estão fechados.
- [ ] Regra de unicidade do apelido (case-insensitive, 3–20 caracteres, letras/números/underscore) e política de liberação no APAGAR foram aceitas.
- [ ] Dia 8 é calculado pela turma/relógio da TD-04, não pela data de deploy; flag `guildas_ativas` desligada até ativação.

**Aceite**
- Apelido válido é único sem diferença de maiúsculas/minúsculas; inválido é recusado com orientação e colisão sugere variações sem divulgar o dono.
- Pessoa pode criar guilda, receber código, entrar por código/link, sair e consultar estado. Tentativa antes do dia 8 recebe data/regra de abertura e não cria registro.
- No começo do dia 8, participantes recebem uma única notificação de liberação com instruções para criar/entrar; convite da guilda usa a cutucada do TD-05, enviada pelo próprio participante.
- Guilda aceita no máximo 30 membros; pessoa pertence a no máximo 3; operações simultâneas na última vaga não excedem limites.
- Código/link de entrada de novo usuário encaminha primeiro ao opt-in/onboarding e à regra de vagas da turma; só inclui membro após onboarding bem-sucedido.
- Sair remove imediatamente do ranking; APAGAR remove vínculos e libera apelido de acordo com a política de retenção aprovada.
- Para outros membros, a única identidade retornada é o apelido; nenhum nome real ou telefone consta na tabela de projeção/DTO.

**DoD específico**
- `uv run pytest tests/unit/guildas -q`; contrato para repositório/identidade; integração para concorrência, limites e apagamento.
- `uv run lint-imports` confirma fronteiras e `uv run alembic check` não indica drift; gates comuns verdes.

---

## TD-08 — Ranking e página pública da guilda

**Referências:** OpenSpec `guildas`; tarefas 8.4–8.6.  
**Objetivo:** apresentar ranking semanal no WhatsApp e em página somente leitura sem revelar tarefas ou dados pessoais.

**História:** como membro, quero ver como minha guilda está indo em relação às metas, sem expor tarefas ou competir por pontos absolutos.

**Escopo e arquivos esperados**
- Query/projeção SQL em `src/tehia/modulos/guildas/providers/` e implementação em `infra/`; migração/view adicionada em revisão própria se necessária.
- `src/tehia/apps/api/rotas/ranking_guilda.py`, template HTML e consulta de tokens; fluxo de ranking sob `modulos/guildas`.
- Testes unitários de regra, integração SQL, `TestClient` com lifespan e testes de HTML/404.

**Dependências:** TD-07 (apelidos, membership, token de página) e TD-01/02 (dias/meta/pontos). Não alterar as tabelas dos cards anteriores; pedir extensão por contrato se dados agregados faltarem.

**DoR específico**
- [ ] Fórmula está congelada: ordenar por número de dias na meta nos últimos 7 dias; desempatar pela média de `min(pontos/meta, 1)`; pontos absolutos nunca são expostos.
- [ ] Token público é bearer secret com entropia aprovada (mínimo 22 caracteres exigidos pela spec), criado por gerador criptograficamente seguro; política de revogação/rotação definida.
- [ ] Página não recebe sessão autenticada nem oferece mutação; domínio do endpoint e exposição via Tunnel são configuração operacional, fora do card.

**Aceite**
- Ranking de texto retorna top 5 e posição da própria pessoa; empate tem ordenação determinística; membros desativados/removidos não aparecem.
- Pontos acima da meta contam no máximo 100% por dia, sem mudar ordem por inflação; resposta contém somente posição, apelido, dias na meta e percentual médio.
- Job semanal e pedido manual são idempotentes e respeitam flag; ausência de dados retorna estado vazio acolhedor, sem erro de infraestrutura disfarçado.
- `GET /g/{token}` mostra apenas ranking autorizado e somente leitura; token inexistente/revogado retorna 404 neutro que não confirma existência da guilda.
- HTML escapa apelidos, usa `noindex`, não carrega scripts/recursos de terceiros e nenhum token/telefone/apelido é gravado em log. Falha de banco não retorna ranking em cache ou conteúdo success-shaped.

**DoD específico**
- `uv run pytest tests/unit/guildas -q` cobre ordenação, empate, teto de 100% e lista vazia.
- `uv run pytest -m integracao tests/integracao/guildas -q` compara a consulta SQL com fixtures conhecidas e mede limites dos dados retornados.
- Teste de API em `with TestClient(app)` valida status 200/404, saída HTML escapada e ausência de dados privados; gates comuns verdes.

---

## TD-09 — Planos e autorização de recursos

**Referências:** OpenSpec `planos-acesso`; tarefas 9.1–9.4; oferta manual da etapa 8.  
**Objetivo:** centralizar a decisão de acesso para desafio, plano completo e plano grátis e apresentar a oferta sem cobrança automática.

**História:** como participante, quero que meus recursos pagos sejam liberados após confirmação manual do Pix e que o vencimento não apague meu histórico.

**Escopo e arquivos esperados**
- `src/tehia/modulos/planos/{dominio,casos_de_uso,providers,infra}/...`; `migrations/versions/<rev>_planos.py`.
- Uma função pura `pode(usuario, recurso, agora)` e caso de uso de ativação manual por operador/configuração; contratos de consulta usados por captura e lembretes.
- Agendamento e textos `oferta.*` para o dia 14 e chamada final no encerramento do dia 21, após o card gerado pelo TD-06.
- Matriz de recursos documentada em teste parametrizado. Integrações dos gates nos pontos de uso são feitas pelos módulos donos mediante interface, sem import cruzado.

**Dependências:** TD-04 para período do desafio; TD-06 para ordenação do card final; identidade/usuário; FL captura, áudio, encaminhada e lembretes com 3 toques. Integração de pagamento automático está fora do escopo.

**DoR específico**
- [ ] Matriz grátis/completo/desafio aceita: social, pontos, bateria, resumo, cards e guildas nunca bloqueados; áudio, encaminhada, 2º/3º toque e limite de lembretes conforme a spec.
- [ ] Semântica de validade definida como intervalo semiaberto `[inicio, valido_ate)` e relógio/fuso do produto definidos; teste no instante exato do vencimento.
- [ ] Quem pode ativar manualmente e quais dados mínimos auditar estão definidos; não registrar dado de cartão, transação ou texto do usuário.

**Aceite**
- Participante dentro dos 21 dias tem acesso completo; plano completo válido também libera todos recursos premium; vencido ou inexistente usa matriz grátis.
- Plano grátis mantém recursos sociais e de desafio e até 3 lembretes/dia, cada um com um toque. O quarto lembrete pode salvar a tarefa sem lembrete e informa o limite.
- Áudio e encaminhada fora do desafio explicam alternativa por texto sem transcrever/processar; grátis não recebe toque 2 ou 3.
- Ativação manual grava usuário, plano, início/fim e ator operador, idempotente para o mesmo comando; plano vencido não remove tarefas, pontos, guildas ou histórico.
- Todas as decisões consultam a mesma regra pura; recurso social não é condicionado por pagamento.
- Oferta é enviada no dia 14 e no encerramento do dia 21 uma única vez por participante, apresenta somente preço/validade configurados e pagamento Pix manual; CTA do dia 21 vem depois da entrega do card, sem embutir preço na imagem.

**DoD específico**
- `uv run pytest tests/unit/planos -q` testa tabela de acesso, início/fim, plano expirado e todos os recursos.
- Integração com Postgres testa ativação, repetição, auditoria mínima e vencimento sem perda de histórico.
- Testes do worker verificam ordem card-final → oferta final, idempotência e ausência de envio se preço/validade estiverem ausentes.
- Testes de contrato nos módulos consumidores provam que aplicam o gate; gates comuns verdes.

---

## TD-10 — Ensaio acelerado e métrica de convite

**Referências:** OpenSpec tarefas 10.1–10.2; cenários distribuídos nos cards TD-01 a TD-09.  
**Objetivo:** prover um ensaio acelerado repetível dos fluxos entregues e medir entradas atribuídas por convite.

**História:** como operador, quero ensaiar o desafio com calendário acelerado e verificar resultados a partir dos eventos, sem adulterar o relógio de produção.

**Escopo e arquivos esperados**
- Consulta SQL documentada para ciclo viral (`novas entradas atribuídas / usuários ativos` no mesmo intervalo), sem painel web nesta fase.
- `tests/integracao/desafio/test_ensaio_acelerado.py`, testes de consulta/métrica e documentação de execução do beta.
- Harness usando `RelogioPort` e fakes existentes para os testes unitários; percurso integral contra Postgres real.
- Sem campanha outbound a não usuários, leitura de eventos privados em logs ou dados de produção nos fixtures.

**Dependências:** para preparar o harness, contratos da base e eventos. Para o ensaio P0, TD-01, TD-02, TD-04 e TD-05 mais captura/lembretes da frente FL. Para o ensaio de jornada completa, TD-01 a TD-09. Integrações com banco rodam em um worker só.

**DoR específico**
- [ ] Valor e validade da oferta são dados de configuração obrigatórios; antes de ativar em produção, o responsável preenche e revisa a configuração. Ausência de preço impede envio e emite erro operacional explícito.
- [ ] Texto de oferta aprovado, pagamento claramente Pix manual, sem promessa de cobrança automática ou acesso antes da confirmação.
- [ ] `RelogioPort` consegue simular 1 dia como 1 hora apenas em teste; nenhuma flag de calendário acelerado fica exposta em produção.
- [ ] Cada job de marco tem chave de idempotência; destinos são participantes que deram opt-in, não contatos importados.
- [ ] O responsável de produto resolveu a divergência de escopo do OpenSpec 10.1: o texto pede card/ranking no beta W2, embora cards sejam P1 e ranking P2. Até essa decisão, o beta W2 só pode reportar os itens P0 que já estão entregues; o card/ranking entram no relatório da jornada completa.

**Aceite**
- Ensaio do beta W2 relata apenas os cenários P0 implementados e mostra eventos de pontos, resumo, turma/convite e captura/lembretes, sem simular como concluídos recursos P1–P3.
- Ensaio acelerado completo, após TD-01–09, percorre os 21 dias e comprova pontos, fechamento/resumo, cards, desbloqueio/ranking, oferta manual e acesso correto do plano.
- Reexecução de jobs ou replay de eventos não duplica pontos, convites, resumos, cards, ranking ou oferta.
- Métrica SQL conta convites atribuídos e entradas ativas dentro de intervalo explicitado, não inclui telefone, e explica denominador/numerador; resultado pode ser reproduzido a partir dos eventos.
- Falha de uma etapa aparece no relatório do ensaio com etapa e erro técnico sem texto pessoal; não é reportada como sucesso e pode ser reexecutada.

**DoD específico**
- `uv run pytest -m integracao tests/integracao/desafio/test_ensaio_acelerado.py -q` contra Postgres real e relógio controlado.
- Testes da consulta viral e configuração de oferta; instruções de beta incluem critérios de interrupção e amostra operacional aprovada.
- `make verificar` e todos os gates do grafo passam; flags P1–P3 continuam desligadas até aceite correspondente. O ensaio P0 pode ser validado antes; o DoD final só fecha após TD-01–09.

---

## Referências técnicas consultadas via Context7

As referências abaixo fundamentam os gates técnicos do DoR/DoD; elas não substituem as ADRs nem as decisões de produto. Conferir novamente a versão disponível no Context7 ao iniciar cada card, pois o índice pode servir documentação atual quando não houver snapshot da versão travada.

- SQLAlchemy 2.0 — AsyncSession, escopo transacional e regra de que uma `AsyncSession` não é segura para uso concorrente: [documentação async ORM](https://github.com/sqlalchemy/sqlalchemy/blob/rel_2_0_55/doc/build/orm/extensions/asyncio.rst).
- Alembic — migrações com upgrade/downgrade e `alembic check` para detectar drift: [tutorial de migrações](https://alembic.sqlalchemy.org/en/latest/_sources/tutorial.rst), [autogenerate/check](https://alembic.sqlalchemy.org/en/latest/autogenerate.html).
- Procrastinate — periodicidade com fuso, avaliação padrão em UTC e possíveis horários ambíguos; isso exige relógio explícito e idempotência por ocorrência: [cron avançado](https://github.com/procrastinate-org/procrastinate/blob/3.12.0/docs/howto/advanced/cron.md).
- Pillow — codificar imagem num `BytesIO` passando explicitamente o formato, sem criar arquivo persistente: [exemplo de save em memória](https://github.com/python-pillow/Pillow/blob/main/Tests/benchmarks.py).
- FastAPI — responder HTML com `HTMLResponse` e manter status 404 para rota não encontrada: [custom response](https://fastapi.tiangolo.com/advanced/custom-response/), [404](https://fastapi.tiangolo.com/tutorial/frontend/).

**Context7 e versões:** consultado localmente via `ctx7 docs`. O índice não tinha snapshots exatos de Alembic 1.13 e FastAPI 0.115 e serviu documentação atual; SQLAlchemy foi consultado para série 2.0, Procrastinate para 3.x e Pillow sem versão no manifesto. O card correspondente deve repetir a consulta, validar a versão efetivamente travada e registrar eventual incompatibilidade antes de codificar.
