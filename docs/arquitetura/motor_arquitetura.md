# Motor de Engajamento: arquitetura de referência

_Projeto TDH, etapa de planejamento (nada é desenvolvido aqui). Versão 1, 07/12/2026. Base: `etapa3_planoMVP.md` (seções 5, 5.1, 5.2, 12 e 13) e `projetoTDH.md` (mapa de recursos, Etapa 4). Legenda: [premissa] = estimativa a validar; [verificar] = confirmar em fonte oficial antes de usar; câmbio de referência US$1 = R$5,50 [premissa]._

![Visão geral do motor](01_visao_geral.png)

## Resumo em 8 linhas

1. **Arquitetura:** um monólito modular em Python (FastAPI) com apps bem definidos em torno do produto. API + workers no mesmo código, um único PostgreSQL. Nada de microserviços.
2. **Canal desacoplado:** o domínio fala com uma porta (`ChannelPort`). WhatsApp não oficial (Fase 1), Meta Cloud API (Fase 2), Web Push do PWA e e-mail são adaptadores trocáveis.
3. **Fila e agendador no próprio Postgres (pg-boss)**, com outbox de eventos de domínio: sem Redis nem Temporal, um banco só para operar e fazer backup.
4. **IA atrás de uma porta e só onde gera valor** (brain dump e quebra de tarefa): LLM barato com saída estruturada e texto pseudonimizado, transcrição sem guardar áudio. Custo esperado: ~R$0,20 por ativo/mês.
5. **Guardas fixas, sem IA:** protocolo de crise (CVV 188), consentimento por finalidade checado antes de cada envio, APAGAR por *crypto-shredding*.
6. **Multi-tenant por linha** (`tenant_id` + RLS). As vertentes são **pacotes de conteúdo** versionados (tom, textos, recursos ligados, limites), não forks do código.
7. **Stack recomendada (caminho híbrido):** Node/Fastify + Supabase Pro + app em região GRU + PWA SvelteKit + Sentry. Fixo de ~R$200–300/mês no piloto [premissa]. n8n fica só no back-office.
8. **Custo por ativo:** ~R$4,25–4,50/mês com 2.000 ativos na Meta oficial (a Meta responde por ~R$3,80). Com 50–100 ativos, ~R$6–7. A meta de ~R$4,60 se mantém se o teto inteligente e o push segurarem o volume de templates.

---

## 1. Princípios e drivers de arquitetura

### 1.1 Drivers (o que manda nas decisões)

| # | Driver | Origem | Efeito na arquitetura |
|---|---|---|---|
| D1 | **Fundador sozinho** (operação e código) | Contexto do projeto | Poucas peças móveis, serviços gerenciados, uma linguagem só, um banco só |
| D2 | **Custo ~R$4,60 por ativo/mês** | Etapa 2, planilha de custos | A tarifa da Meta domina: o produto precisa de teto de mensagens, push gratuito e LLM só onde gera valor |
| D3 | **LGPD com dado sensível** (medicação, humor) | LGPD art. 11, política de dados | Dados no Brasil, criptografia por usuário, consentimento por finalidade, exclusão por comando, nenhum áudio guardado |
| D4 | **Anvisa (RDC 657/2022) e conselhos** | Etapa 1 | Nenhuma lógica clínica: o sistema registra e organiza, não interpreta nem recomenda |
| D5 | **Crise com protocolo fixo** | Plano MVP 3.3 | Detector determinístico antes de qualquer IA, com resposta pronta e alerta humano |
| D6 | **Risco de plataforma** (termos do WhatsApp contra provedores de IA; banimento na API não oficial) | Etapa 4.4, seção 12 | Canal atrás de uma porta, PWA com push desde o MVP, identidade do usuário independente do número |
| D7 | **Multi-vertente e multi-profissional** (TDAH → psicólogos/TOs → estudo → nutri → fitness) | Etapa 4.6 | Tenancy no modelo de dados desde o dia 1; vertente = configuração + conteúdo |
| D8 | **Aprender rápido** (hipóteses H1 a H7) | Plano MVP seção 1 | Eventos de domínio bem modelados: as métricas saem do próprio banco |

### 1.2 Princípios

1. **Monólito primeiro, módulos com fronteira clara.** Cada módulo (canal, conversa, agendamento, regras, IA, consentimento, relatórios, tenancy) expõe uma interface interna e não lê as tabelas dos outros. Dá para extrair depois, se um dia for preciso.
2. **O domínio não sabe qual é o canal.** Tarefa, lembrete, check-in e sequência existem sem o WhatsApp. O canal é só transporte com capacidades (botões, janela de 24h, custo por envio).
3. **Determinismo antes de IA.** Ordem de roteamento: botão → comando → regex/regra → LLM como último recurso. A IA nunca decide sobre crise, saúde ou envio.
4. **Privacidade por padrão.** Coletar o mínimo, cifrar o que é sensível, checar o consentimento no ponto de uso (`can(user, purpose)`) e não na interface.
5. **Custo é requisito funcional.** Cada envio registra o custo estimado. O seletor de canal e o teto inteligente fazem parte do domínio.
6. **Tudo idempotente e reexecutável.** Webhooks e jobs podem chegar duas vezes. Chaves de idempotência (`wamid`, `job_id`) e o outbox garantem efeito único.
7. **Configuração em vez de código por vertente.** Uma nova vitrine é um pacote de conteúdo e um número, não um branch.
8. **Operável por uma pessoa.** Alertas acionáveis, painel interno mínimo, *runbooks* curtos, deploy com um comando.

### 1.3 Trade-offs assumidos

| Escolha | Ganha | Perde | Quando revisitar |
|---|---|---|---|
| Monólito modular | Velocidade, um deploy, transações locais | Escala independente por módulo | Mais de ~3 devs ou um módulo com carga muito diferente (ex.: transcrição) |
| Fila no Postgres (pg-boss) | Zero infraestrutura extra, backup único, transação junto com o domínio | Vazão menor que Redis/Kafka (folgada até dezenas de milhares de jobs/hora [premissa]) | Mais de ~50 mil ativos ou latência de fila acima do RNF |
| Banco compartilhado com RLS | Simples, barato, consultas entre tenants para operação | Isolamento físico menor; um bug de RLS vaza dados | Cliente B2B que exija banco dedicado (vira tenant "silo") |
| LLM de API externa (EUA) | Qualidade, custo ínfimo, zero operação | Transferência internacional (LGPD art. 33) | Se o parecer jurídico vetar, ou quando houver modelo equivalente hospedado no Brasil |
| PWA em vez de app nativo | Um código, push grátis, sem loja | Push no iOS exige instalar na tela inicial (iOS 16.4+), engajamento menor que nativo | Se mais de 30% abrirem o link toda semana (gatilho da V2) |
| Evolution na Fase 1 | Custo quase zero e rapidez | Viola os termos da Meta, risco de banimento | Gatilhos da seção 12 do plano: mais de 100 usuários, banimento ou sinal positivo |

---

## 2. Modelo C4

> Os diagramas usam `flowchart` do Mermaid com a convenção visual do C4 (pessoa em azul escuro, sistema/contêiner em azul, externo em cinza, risco em vermelho tracejado). A sintaxe nativa `C4Context` / `C4Container` do Mermaid ainda é experimental e gera layouts sobrepostos com mais de 10 elementos, por isso não foi usada. As imagens foram geradas com Mermaid 11 (layout ELK nos níveis 1 a 3).

### 2.1 Nível 1: Contexto

![C4 Contexto](02_c4_contexto.png)

```mermaid
flowchart TB
  classDef person fill:#08427b,stroke:#052e56,color:#fff,rx:12,ry:12
  classDef system fill:#1168bd,stroke:#0b4884,color:#fff
  classDef ext fill:#8a8a8a,stroke:#6b6b6b,color:#fff
  classDef extRisk fill:#fff,stroke:#c0392b,color:#c0392b,stroke-dasharray:6 4

  U["<b>Usuário final</b><br/>[Pessoa]<br/>Adulto com TDAH, concurseiro,<br/>paciente de nutri/TO, aluno fitness"]:::person
  P["<b>Profissional</b><br/>[Pessoa]<br/>Psicólogo, TO, mentor, nutricionista,<br/>personal. Configura e acompanha"]:::person
  A["<b>Aliado familiar</b><br/>[Pessoa]<br/>Recebe só o positivo,<br/>com consentimento"]:::person
  O["<b>Operador</b><br/>[Pessoa]<br/>Fundador: suporte, alertas<br/>de crise, opt-outs, métricas"]:::person

  S["<b>Motor de Engajamento</b><br/>[Sistema de software]<br/>Lembretes escalonados, check-ins, brain dump,<br/>quebra de tarefa, sequência sem culpa, relatórios.<br/>Multi-tenant, multi-vertente (vitrines: TDH, Estudo, Fit...)"]:::system

  WA["<b>WhatsApp Cloud API</b><br/>[Meta, oficial]<br/>Fase 2 em diante"]:::ext
  EV["<b>Evolution API / Baileys</b><br/>[Não oficial]<br/>Só Fase 1, sem dado de saúde"]:::extRisk
  WP["<b>Web Push</b><br/>[FCM / APNs / Mozilla]<br/>PWA, custo zero por envio"]:::ext
  GC["<b>Google Agenda</b><br/>[API, só leitura]<br/>Avisos de saída"]:::ext
  AI["<b>Provedores de IA</b><br/>[LLM + transcrição]<br/>Sem retenção, sem treino"]:::ext
  PAY["<b>PSP / Pix</b><br/>[Asaas, Mercado Pago...]<br/>Assinatura pós-trial"]:::ext
  EM["<b>E-mail transacional</b><br/>[SES / Resend]<br/>Relatório ao profissional"]:::ext
  CV["<b>CVV 188 / SAMU 192</b><br/>[Referência fixa]<br/>Sem integração, só encaminhamento"]:::extRisk

  U -- "Conversa, botões, áudio<br/>(WhatsApp ou PWA)" --> S
  P -- "Cadastra rotinas/pacotes,<br/>lê relatório semanal" --> S
  S -- "Resumo positivo semanal" --> A
  O -- "Opera e audita<br/>(painel interno)" --> S

  S -- "Templates e respostas<br/>(HTTPS/webhook)" --> WA
  S -. "Protótipo (Fase 1)" .-> EV
  S -- "Notificações push" --> WP
  S -- "Lê eventos (OAuth)" --> GC
  S -- "Texto pseudonimizado,<br/>áudio efêmero" --> AI
  S -- "Cobrança e webhooks" --> PAY
  S -- "Link com expiração" --> EM
  S -. "Mensagem fixa de crise" .-> CV
```

**Leitura:** o sistema tem quatro tipos de pessoa. O aliado só recebe mensagens. O CVV aparece como referência externa sem integração, porque o protocolo de crise só encaminha. A Evolution aparece tracejada porque é descartável.

### 2.2 Nível 2: Contêineres

![C4 Contêineres](03_c4_conteineres.png)

```mermaid
flowchart TB
  classDef person fill:#08427b,stroke:#052e56,color:#fff
  classDef cont fill:#438dd5,stroke:#2e6295,color:#fff
  classDef db fill:#2b7a78,stroke:#1d5452,color:#fff
  classDef ext fill:#8a8a8a,stroke:#6b6b6b,color:#fff
  classDef extRisk fill:#fff,stroke:#c0392b,color:#c0392b,stroke-dasharray:6 4
    U["<b>Usuário final</b><br/>[Pessoa]"]:::person
    P["<b>Profissional / Operador</b><br/>[Pessoa]"]:::person
    WA["<b>WhatsApp Cloud API</b><br/>[Meta, oficial]"]:::ext
    EVO["<b>Evolution API</b><br/>[contêiner em VPS, só Fase 1]"]:::extRisk
    PUSH["<b>Web Push</b><br/>[FCM / APNs]"]:::ext

  subgraph B["Motor de Engajamento  [fronteira do sistema, hospedado no Brasil, São Paulo]"]
    direction TB
      PWA["<b>PWA do usuário</b><br/>[Next.js + Service Worker]<br/>Hoje, histórico, Wrapped, push,<br/>plano B de canal"]:::cont
      WEB["<b>Painel do profissional + admin</b><br/>[mesmo app web, rotas protegidas]<br/>vínculos, pacotes, relatórios, alertas de crise"]:::cont
      API["<b>API + Webhooks</b><br/>[Python, FastAPI]<br/>monólito modular: domínio, orquestrador,<br/>regras, adaptadores de canal"]:::cont
      WK["<b>Workers</b><br/>[mesmo código, outro processo]<br/>agendador, envios, IA,<br/>relatórios, sync de agenda"]:::cont
      DB[("<b>PostgreSQL 16</b><br/>[Supabase ou RDS, sa-east-1]<br/>dados por tenant (RLS), pgcrypto,<br/>outbox, fila pg-boss")]:::db
      ST[("<b>Object storage</b><br/>[S3 / Supabase Storage SP]<br/>PDFs e cards com TTL")]:::db
  end
    LLM["<b>LLM + STT</b><br/>[via porta de IA]"]:::ext
    GCAL["<b>Google Agenda</b><br/>[só leitura]"]:::ext
    PSP["<b>PSP / Pix</b>"]:::ext
    MAIL["<b>E-mail</b><br/>[SES / Resend]"]:::ext
    OBS["<b>Observabilidade</b><br/>[Sentry + Better Stack]"]:::ext

  U -- "conversa" --> WA
  U -. "Fase 1" .-> EVO
  U -- "HTTPS" --> PWA
  P -- "HTTPS + login" --> WEB
  WA -- "webhook assinado" --> API
  EVO -. "webhook" .-> API
  PWA -- "JSON/HTTPS" --> API
  WEB -- "JSON/HTTPS" --> API
  API -- "SQL, enfileira jobs" --> DB
  WK -- "SQL, consome jobs" --> DB
  WK -- "grava PDF/card" --> ST
  WK -- "envia mensagens" --> WA
  WK -- "envia push" --> PUSH
  PUSH -- "notificação" --> PWA
  WK -- "prompts fechados" --> LLM
  WK -- "lê eventos" --> GCAL
  WK -- "link do relatório" --> MAIL
  API -- "cobrança e webhooks" --> PSP
  API -- "erros, traces sem PII" --> OBS
```

| Contêiner | Tecnologia sugerida | Responsabilidade | Observações |
|---|---|---|---|
| API + Webhooks | Python + FastAPI | Recebe webhooks (Meta, Evolution, PSP), serve a API do PWA e do painel, roda o orquestrador de conversa | Responde ao webhook em < 2 s e processa o resto em job |
| Workers | Mesmo repositório, entrypoint `worker` | Consome a fila: envios, toques de lembrete, IA, relatórios, sync de agenda, outbox | Escala horizontal trocando o número de réplicas |
| PWA do usuário | Next.js com estrutura PWA + Service Worker | Tela "hoje", histórico, Wrapped, opt-in de push, push notifications do MVP, plano B de canal | Login por link mágico enviado no próprio chat |
| Painel do profissional + admin | Mesmo app web, rotas protegidas | Vínculos, códigos, relatórios, pacotes (V2), alertas de crise e opt-outs (admin) | MFA obrigatório para admin |
| PostgreSQL | Supabase Pro (São Paulo) ou RDS sa-east-1 | Domínio, consentimentos, fila pg-boss, outbox, métricas | PITR ligado, backups cifrados |
| Object storage | Supabase Storage / S3 sa-east-1 | PDFs de relatório e cards do Wrapped | TTL de 30 dias, URLs assinadas |
| Evolution API | Contêiner em VPS | Só na Fase 1 | Desligada e apagada ao fim da fase |

### 2.3 Nível 3: Componentes do Engagement Engine

![C4 Componentes](04_c4_componentes.png)

```mermaid
flowchart TB
  classDef comp fill:#85bbf0,stroke:#5d82a8,color:#0b2540,text-align:left
  classDef guard fill:#f6d365,stroke:#b8860b,color:#3d2c00
  classDef port fill:#ffffff,stroke:#438dd5,color:#0b2540,stroke-width:3px
  classDef db fill:#2b7a78,stroke:#1d5452,color:#fff
  classDef ext fill:#8a8a8a,stroke:#6b6b6b,color:#fff
    WA["WhatsApp Cloud API<br/>(Meta, Fase 2+)"]:::ext
    EV["Evolution API<br/>(só Fase 1)"]:::ext
    PWAc["PWA / Web Push"]:::ext

  subgraph ENG["Engagement Engine  [monólito modular Node/TypeScript: API + workers]"]
    direction TB
      INB["<b>1. Adaptadores de entrada</b><br/>webhook → InboundMessage<br/>valida assinatura, idempotência<br/>baixa áudio em memória"]:::comp
      CRISE["<b>2. Guarda de crise + comandos</b><br/>regra/palavra-chave, resposta FIXA<br/>CVV 188 / SAMU 192, pausa, alerta humano<br/>PAUSAR · PARAR · APAGAR · MEUS DADOS"]:::guard
      ORQ["<b>3. Orquestrador de conversa</b><br/>roteador: botão > comando > regex > LLM<br/>máquina de estados (onboarding,<br/>confirmar lista, quebra de tarefa)"]:::comp
      IA["<b>4. Módulo de IA (AIPort)</b><br/>transcrição (áudio descartado)<br/>pseudonimizador → LLM barato<br/>extrator JSON, quebra de tarefa, cache"]:::comp
      DOM[("<b>5. Domínio + outbox</b><br/>Tarefa, Lembrete, Check-in,<br/>Sequência, Evento (Postgres)")]:::db
      REL["<b>6. Relatórios e insights</b><br/>agregador semanal (sem interpretar)<br/>link com expiração / PDF, Wrapped"]:::comp
      SCH["<b>7. Agendador</b><br/>rotinas → ocorrências (RRULE, fuso)<br/>fila pg-boss: retry, cancelamento<br/>sync Google Agenda (aviso de saída)"]:::comp
      NUD["<b>8. Motor de regras / nudges</b><br/>escalonamento (até 3 toques)<br/>teto inteligente + horário de silêncio<br/>sequência sem culpa, seletor de canal"]:::comp
      CP{{"<b>9. ChannelPort</b><br/>send(msg, capacidades)<br/>adapters: Meta · Evolution · Push · E-mail"}}:::port
    subgraph CROSS["Transversais (todo módulo consulta)"]
      direction TB
      CONS["<b>Consentimento e privacidade</b><br/>livro de consentimentos por finalidade<br/>can(user, purpose) · exportar/apagar<br/>cifra por usuário (crypto-shred)"]:::guard
      TEN["<b>Tenancy e vertentes</b><br/>resolve tenant/marca pelo número<br/>pacote de conteúdo: tom, textos,<br/>recursos ligados, limites"]:::comp
    end
  end
    AIx["LLM + STT"]:::ext
    GCx["Google Agenda"]:::ext
    OUTx["WhatsApp · Push · E-mail"]:::ext

  WA --> INB
  EV --> INB
  PWAc --> INB
  INB --> CRISE --> ORQ
  ORQ --> IA
  ORQ --> DOM
  IA --> AIx
  DOM --> REL
  DOM -- "eventos" --> SCH
  SCH --> GCx
  SCH -- "job vence" --> NUD
  NUD --> CP
  REL --> CP
  ORQ -- "resposta" --> CP
  CP --> OUTx
  CONS -.- NUD
  CONS -.- REL
  TEN -.- ORQ
```

| Componente | Responsabilidade | Interface principal | Notas de projeto |
|---|---|---|---|
| **1. Adaptadores de entrada** | Normalizar webhooks em `InboundMessage {tenant, user, kind: text/button/audio, payload, externalId}` | `onInbound(raw) → InboundMessage` | Valida assinatura (`X-Hub-Signature-256`), deduplica por `externalId`, baixa o áudio para a memória e nunca para o disco |
| **2. Guarda de crise + comandos** | Primeira etapa de todo inbound. Detecta palavras-chave e regras de crise, responde com texto fixo, pausa lembretes e alerta o operador. Trata PAUSAR/PARAR/APAGAR/MEUS DADOS/AJUDA | `check(msg) → Handled \| Continue` | Lista de termos versionada e revisada por profissional; falso positivo é aceitável, falso negativo não. Também roda sobre a transcrição do áudio |
| **3. Orquestrador de conversa** | Roteia a intenção e conduz diálogos curtos (onboarding, confirmar lista, escolher horário) | `handle(msg, state) → Actions[]` | Máquina de estados explícita por fluxo; estado em tabela com TTL. Textos vêm do pacote de conteúdo |
| **4. Módulo de IA** | Transcrição, pseudonimização, extração de tarefas (JSON), quebra de tarefa | `AIPort.transcribe()`, `AIPort.extractTasks()`, `AIPort.breakTask()` | Prompts fechados, saída com schema, cache por hash, limite de chamadas por usuário/dia, fallback "não entendi, pode listar?" |
| **5. Domínio + outbox** | Entidades e invariantes; grava evento de domínio na mesma transação | `TaskService`, `CheckinService` | Eventos: `TaskCreated`, `TaskCompleted`, `ReminderSnoozed`, `CheckinRecorded`, `ConsentChanged`... |
| **6. Relatórios e insights** | Agrega a semana, renderiza link/PDF, Wrapped mensal, resumo do aliado | `buildWeekly(vinculo, semana)` | Só números autorrelatados, sem interpretação; rodapé fixo "não substitui avaliação clínica" |
| **7. Agendador** | Converte rotinas (RRULE + fuso + silêncio) em ocorrências e jobs; lê o Google Agenda e cria avisos de saída | `plan(user, day)`, `schedule(job, at)`, `cancel(key)` | Jobs com `singletonKey` (ex.: `reminder:{id}:touch:{n}`), o que torna o cancelamento trivial |
| **8. Motor de regras / nudges** | Decide se e como enviar: escalonamento, teto diário, horário de silêncio, recuo após 2 sem resposta, sequência sem culpa, seletor de canal | `decide(job, context) → Send \| Skip \| Defer` | Regras puras (sem I/O), fáceis de testar; parâmetros vêm do pacote da vertente |
| **9. ChannelPort** | Envia pela melhor rota disponível, respeitando as capacidades do canal | `send(msg, caps) → Receipt` | Adapters: Meta, Evolution, Web Push, E-mail; depois SMS/RCS. Registra `ENVIO` com custo estimado |
| **Consentimento e privacidade** | Livro de consentimentos por finalidade e versão; `can(user, purpose)`; exportar/apagar | `ConsentPolicy.can()`, `Dsar.export()`, `Dsar.erase()` | Checado no envio e na geração do relatório, não só na interface |
| **Tenancy e vertentes** | Resolve tenant/marca pelo `phone_number_id` ou domínio; carrega o pacote de conteúdo | `TenantContext`, `ContentPack.get(key)` | Define o `tenant_id` na sessão do Postgres para a RLS valer |

### 2.4 Nível 4: Modelo de dados (núcleo)

![Modelo de dados](06_modelo_dados.png)

```mermaid
erDiagram
  direction LR
  TENANT ||--o{ VERTENTE : "oferece"
  VERTENTE ||--o{ PACOTE_CONTEUDO : "versiona"
  TENANT ||--o{ PROFISSIONAL : "tem"
  TENANT ||--o{ USUARIO : "atende"
  PROFISSIONAL ||--o{ VINCULO : "acompanha"
  USUARIO ||--o{ VINCULO : "aceita"
  USUARIO ||--o{ IDENTIDADE_CANAL : "fala por"
  USUARIO ||--o{ CONSENTIMENTO : "concede"
  USUARIO ||--o{ ROTINA : "segue"
  PACOTE_CONTEUDO ||--o{ ROTINA : "modelo de"
  ROTINA ||--o{ TAREFA : "gera"
  USUARIO ||--o{ TAREFA : "cria"
  TAREFA ||--o{ LEMBRETE : "agenda"
  LEMBRETE ||--o{ ENVIO : "toques"
  USUARIO ||--o{ CHECKIN : "registra"
  USUARIO ||--o{ EVENTO : "produz"
  USUARIO ||--o{ SEQUENCIA_SEMANA : "acumula"
  USUARIO ||--o{ ALIADO : "convida"
  VINCULO ||--o{ RELATORIO : "recebe"
  USUARIO ||--o| CONEXAO_AGENDA : "autoriza"

  TENANT {
    uuid id PK
    text nome_marca
    text dominio_ou_numero
    jsonb config
  }
  VERTENTE {
    uuid id PK
    uuid tenant_id FK
    text codigo "tdah, estudo, nutri, fit"
    bool dado_saude
  }
  PACOTE_CONTEUDO {
    uuid id PK
    uuid vertente_id FK
    int versao
    jsonb textos_tom_recursos
  }
  PROFISSIONAL {
    uuid id PK
    uuid tenant_id FK
    text registro "CRP, CRM, CRN"
    text email_cifrado
  }
  USUARIO {
    uuid id PK
    uuid tenant_id FK
    uuid vertente_id FK
    text fuso
    jsonb silencio
    text status "trial, ativo, pausado"
    bytea chave_dek_cifrada
  }
  IDENTIDADE_CANAL {
    uuid id PK
    uuid usuario_id FK
    text canal "wa_meta, wa_evo, push, email"
    text endereco_hash
    bytea endereco_cifrado
  }
  VINCULO {
    uuid id PK
    uuid profissional_id FK
    uuid usuario_id FK
    text codigo
    timestamptz ativo_desde
    timestamptz revogado_em
  }
  CONSENTIMENTO {
    uuid id PK
    uuid usuario_id FK
    text finalidade "servico, saude, relatorio, aliado, pesquisa, agenda"
    int versao_termo
    timestamptz concedido_em
    timestamptz revogado_em
  }
  ROTINA {
    uuid id PK
    uuid usuario_id FK
    text tipo "checkin_med, checkin_humor, plano_dia"
    text rrule
  }
  TAREFA {
    uuid id PK
    uuid usuario_id FK
    bytea titulo_cifrado
    text status
    timestamptz prazo
    uuid tarefa_pai FK
  }
  LEMBRETE {
    uuid id PK
    uuid tarefa_id FK
    timestamptz quando
    int toque_atual
    text job_id
  }
  ENVIO {
    uuid id PK
    uuid lembrete_id FK
    text canal
    text id_externo
    text status
    numeric custo_estimado
  }
  CHECKIN {
    uuid id PK
    uuid usuario_id FK
    text tipo "medicacao, humor, dia"
    smallint valor
    date dia
  }
  EVENTO {
    bigint id PK
    uuid usuario_id FK
    text tipo "TaskCompleted, Snoozed..."
    jsonb payload_minimo
    timestamptz em
  }
  SEQUENCIA_SEMANA {
    uuid usuario_id FK
    date semana
    smallint dias_ativos
    smallint folgas
  }
  ALIADO {
    uuid id PK
    uuid usuario_id FK
    bytea contato_cifrado
    bool ativo
  }
  RELATORIO {
    uuid id PK
    uuid vinculo_id FK
    date semana
    text token_link
    timestamptz expira_em
    timestamptz aberto_em
  }
  CONEXAO_AGENDA {
    uuid usuario_id FK
    bytea refresh_token_cifrado
    text escopo "calendar.events.readonly"
  }
```

**Regras do modelo:**
- Toda tabela de usuário leva `tenant_id` (omitido no diagrama para legibilidade) com política RLS `tenant_id = current_setting('app.tenant_id')`.
- **Campos sensíveis cifrados por usuário** (título de tarefa, contato do aliado, endereço de canal, token do Google) com uma DEK por usuário, cifrada por uma chave mestra no KMS/Vault. APAGAR destrói a DEK (*crypto-shredding*): os dados ficam ilegíveis inclusive nos backups, que expiram depois.
- `IDENTIDADE_CANAL` separa a pessoa do número: o mesmo usuário pode ter WhatsApp e push, e trocar de canal sem perder histórico (plano B).
- `EVENTO` guarda só o payload mínimo (ids, tipo, horário), nunca texto livre. É a fonte das métricas (north-star, D30, reativação).
- Check-ins de medicação e humor só são gravados se houver `CONSENTIMENTO(finalidade='saude')` ativo. Na Fase 1 esse consentimento nem é oferecido.
- Conversa bruta não é persistida. Só o estado do diálogo (com TTL de 24 h) e os resultados confirmados (tarefas, check-ins).

---

## 3. Esquema visual geral: fluxo de uma mensagem

![Sequência do lembrete](05_sequencia_lembrete.png)

```mermaid
sequenceDiagram
  autonumber
  participant SCH as Agendador<br/>(pg-boss)
  participant RUL as Motor de regras
  participant POL as Consentimento
  participant CH as ChannelPort<br/>(Adapter Meta)
  participant WA as WhatsApp<br/>Cloud API
  actor U as Usuário
  participant IN as Webhook +<br/>Orquestrador
  participant DOM as Domínio<br/>(Postgres + outbox)
  participant STK as Sequência
  participant REP as Relatórios
  actor PRO as Profissional

  SCH->>RUL: job "lembrete 123 toque 1" (19:00, fuso do usuário)
  RUL->>RUL: horário de silêncio? teto diário? tarefa ainda aberta?
  RUL->>POL: can(user, "lembretes")
  POL-->>RUL: ok (consentimento v3)
  RUL->>CH: send(template "lembrete", botões Fiz/Adiar/Hoje não)
  CH->>WA: POST /messages (template utilidade ou sessão 24h)
  WA-->>U: "Hora de pagar a luz ⚡ [Fiz] [Adiar 30 min] [Hoje não]"
  RUL->>SCH: agenda toque 2 em +30 min (cancelável)
  WA-->>IN: status delivered/read (webhook)
  U->>WA: toca [Fiz]
  WA->>IN: webhook assinado (button_reply)
  IN->>IN: valida assinatura, idempotência (wamid), guarda de crise
  IN->>DOM: TaskCompleted(tarefa, origem=lembrete 123) + outbox
  IN->>SCH: cancela toques 2 e 3
  IN->>CH: resposta na janela de 24h: "Feito! 3 de 7 nesta semana"
  CH->>WA: POST /messages (sessão)
  DOM-->>STK: evento TaskCompleted (outbox → worker)
  STK->>DOM: atualiza semana ativa (sem punir falhas)
  alt sem resposta em 30 min
    SCH->>RUL: toque 2 → mesmo fluxo, toque 3 é "última chamada"
    RUL->>RUL: 2 lembretes seguidos sem resposta → reduz ritmo amanhã
  end
  Note over SCH,REP: Domingo 18h: resumo ao usuário com [Ver antes] [Não enviar desta vez]
  SCH->>REP: job "relatório semanal" (segunda 8h)
  REP->>POL: can(user, "compartilhar_com_profissional")
  POL-->>REP: ok (revogável)
  REP->>DOM: agrega semana (só autorrelato, sem interpretação)
  REP->>CH: link com expiração (7 dias) via e-mail/template
  CH-->>PRO: "Relatório semanal de M. está pronto"
```

**Pontos de projeto que o diagrama mostra:**
1. **Antes de enviar**, o motor checa silêncio, teto diário, se a tarefa ainda está aberta e o consentimento. Se algo falhar, o job é adiado ou descartado e o descarte é registrado.
2. **O escalonamento é feito de jobs canceláveis** (`singletonKey` por toque). Tocar em Fiz cancela os toques seguintes na mesma transação que registra o evento.
3. **A resposta ao botão sai dentro da janela de 24 h** (mensagem de serviço). O lembrete proativo é template de utilidade, e é aí que mora o custo. O seletor de canal prefere push quando o usuário tem PWA instalado e o lembrete não é crítico [premissa a testar no piloto].
4. **A sequência é derivada de eventos** (outbox → worker), e não atualizada no caminho crítico da resposta.
5. **O relatório ao profissional checa o consentimento no momento de gerar**, não no momento do vínculo. O usuário pode vetar o envio da semana no domingo.


---

## 4. Decisões de arquitetura (ADRs)

_Formato curto: contexto → decisão → alternativas → consequências. Status de todas: **proposta**, a confirmar antes do código da Fase 1._

### ADR-01. Monólito modular, não microserviços
- **Contexto:** uma pessoa constrói e opera; o volume previsto é de centenas a poucos milhares de ativos; os fluxos cruzam módulos (Fiz → evento → sequência → relatório).
- **Decisão:** um repositório e uma base de código TypeScript com módulos de fronteira explícita (`/modules/channel`, `/conversation`, `/scheduling`, `/rules`, `/ai`, `/consent`, `/reports`, `/tenancy`). Dois entrypoints: `api` e `worker`. As regras de dependência entre módulos são checadas no CI (ex.: `dependency-cruiser`).
- **Alternativas:** microserviços (custo operacional proibitivo para um fundador); serverless com funções soltas (agendamento e estado ficam espalhados, *cold start* e debugging difíceis).
- **Consequências:** deploy único, transações locais, testes simples. Para extrair um módulo no futuro (ex.: transcrição), basta trocar a chamada interna por fila.

### ADR-02. Canal como porta com adaptadores (ports & adapters) e modelo de capacidades
- **Contexto:** a Fase 1 usa a Evolution, a Fase 2 a Meta, o PWA é o plano B, e há risco regulatório (termos do WhatsApp de 15/01/2026 contra provedores de IA [verificar]).
- **Decisão:** interface `ChannelPort { send(OutboundMessage, Capabilities): Receipt; onInbound(raw): InboundMessage }`. O domínio produz mensagens abstratas (texto + até 3 botões + lista + mídia). Cada adapter declara capacidades (`buttons: 3`, `window24h: true`, `costPerTemplate`, `supportsAudio`) e degrada (botões viram "responda 1, 2 ou 3" em SMS). Os templates da Meta ficam num registro por tenant que mapeia `templateKey → nome/idioma/variáveis`.
- **Alternativas:** usar o SDK do BSP direto no domínio (lock-in); construtor de fluxo de BSP (Blip, Botpress), que dificulta lembretes proativos e sequência.
- **Consequências:** trocar Evolution por Meta ou acrescentar push é escrever um adapter, sem mexer no domínio. O teste de contrato roda igual para todos os adapters.

### ADR-03. Fila e agendador no PostgreSQL com pg-boss
- **Contexto:** lembretes escalonados exigem jobs atrasados, canceláveis, idempotentes e com retry; o fundador não quer operar mais uma peça.
- **Decisão:** **pg-boss** sobre o mesmo Postgres. `singletonKey` por toque (`reminder:{id}:touch:{n}`), `startAfter` para o horário, *dead letter* para falhas, cron do pg-boss para rotinas diárias (planejar o dia de cada fuso às 00:05). O planejador materializa só as próximas 24–48 h de ocorrências.
- **Alternativas:**
  | Opção | Prós | Contras | Veredito |
  |---|---|---|---|
  | **Postgres + pg-boss** | Zero infra extra, job criado na mesma transação do domínio, backup único | Vazão menor (suficiente até dezenas de milhares de ativos [premissa]) | **Escolhida** |
  | BullMQ + Redis | Muito rápido, painel pronto | Mais um serviço (Redis gerenciado em SP custa mais), consistência dupla banco/fila | Só se a fila virar gargalo |
  | Temporal (Cloud ou self-host) | Workflows duráveis, ótimo para escalonamento | Curva de aprendizado alta; o Temporal Cloud cobra por ação e não tem região no Brasil [verificar] | Excessivo para o MVP |
  | Cron do n8n / Supabase `pg_cron` puro | Simples | Sem cancelamento por chave nem retry fino; frágil | Só no concierge |
- **Consequências:** o domínio grava o lembrete e enfileira o job na **mesma transação** (sem perder nem duplicar job). A pontualidade depende do *polling* (intervalo de 1–2 s), dentro do RNF.

### ADR-04. Eventos de domínio com outbox, sem broker
- **Decisão:** toda mudança relevante grava uma linha em `EVENTO` (outbox) na mesma transação. Um worker publica para os consumidores internos (sequência, métricas, aliado, relatórios) via jobs pg-boss.
- **Alternativas:** Kafka/SNS (desnecessário), triggers do Postgres (lógica escondida, difícil de testar).
- **Consequências:** métricas e H1–H7 saem de SQL sobre `EVENTO`; reprocessar é reler eventos. É a base do Wrapped e do relatório.

### ADR-05. IA atrás de uma porta, com modelo barato, saída estruturada e pseudonimização
- **Contexto:** a IA entra em três pontos (transcrição, brain dump → lista, quebra de tarefa), mais um fallback de roteamento. Custo e privacidade importam mais que qualidade de ponta.
- **Decisão:**
  - `AIPort` com implementações trocáveis por configuração. Hoje: **LLM pequeno** (Claude Haiku 5.5, US$0,10 / US$0,50 por milhão de tokens de entrada/saída, preço de tabela de nov/2026, ou equivalente Gemini Flash-Lite / GPT mini [verificar]) com **saída em JSON schema**; **transcrição** com `gpt-4o-mini-transcribe` (~US$0,003/min [verificar]) ou Whisper large-v3-turbo via Groq (~US$0,04/hora de áudio [verificar]).
  - **Pseudonimizador** antes do prompt: troca nomes próprios, telefones, e-mails e nomes de medicamento por marcadores. O prompt nunca leva `user_id`, só um id efêmero.
  - **Contratos:** API sem retenção para treino; pedir *zero data retention* onde houver; DPA assinado.
  - **Proteções:** prompts fechados e versionados, limite de chamadas por usuário/dia (ex.: 20), cache por hash do texto normalizado (a quebra de "arrumar o quarto" se repete muito), timeout de 15 s com fallback sem IA.
- **Estimativa de custo por ativo/mês [premissa]:** ~30 chamadas × (1,5 mil tokens de entrada + 300 de saída) ≈ US$0,01 no LLM; ~6 min de áudio ≈ US$0,02 na transcrição. **Total de IA ≈ R$0,15–0,25 por ativo/mês**, mesmo dobrando o uso.
- **Alternativas:** Whisper/LLM auto-hospedados no Brasil (elimina a transferência internacional, mas exige GPU e operação: inviável sozinho); Amazon Bedrock em sa-east-1, que serve para mover a inferência para o Brasil quando os modelos adequados estiverem disponíveis lá [verificar].
- **Consequências:** há **transferência internacional de dados** (LGPD art. 33), coberta por cláusulas-padrão (Res. CD/ANPD nº 19/2024) e minimizada pela pseudonimização. Precisa constar no RIPD e no aviso de privacidade. Na Fase 1, sem dado de saúde, o risco é menor.

### ADR-06. Hospedagem no Brasil (São Paulo)
- **Contexto:** dado sensível; preferência por manter dados e processamento no Brasil; um operador só.
- **Decisão:** **banco, storage e compute em São Paulo.** Recomendado: **Supabase Pro em sa-east-1** (Postgres gerenciado com PITR, Storage e Auth para o painel) + **app (api/worker) em contêiner na região GRU** (Fly.io `gru` [verificar disponibilidade e preço], ou AWS Lightsail/ECS em sa-east-1 como alternativa). Não usar Edge Functions do Supabase para dado sensível, porque elas rodam fora do Brasil.
- **Alternativas:** AWS completa em sa-east-1 (RDS, ECS, SQS, KMS): mais controle e conformidade, mas fixo de R$700+ e mais operação; nuvem nacional (Magalu Cloud, região BR-SE1 [verificar]): bom discurso de soberania, ecossistema menor; Railway/Render (sem região no Brasil [verificar]): descartados para dado de saúde.
- **Consequências:** latência baixa para o usuário e para os webhooks. A região sa-east-1 é ~30–50% mais cara que a dos EUA, mas o volume é pequeno. É preciso revisar os suboperadores do Supabase (logs, suporte).

### ADR-07. n8n só para protótipo e back-office, nunca no núcleo
- **Contexto:** o plano previa Evolution + n8n na Fase 1.
- **Decisão:** o **domínio, o agendamento e o roteamento de conversa ficam em código desde a Fase 1** (fino, mas com o modelo de dados e o `ChannelPort` definitivos). O n8n (self-hosted no mesmo VPS da Evolution, ou no servidor da app) pode ser usado para automações de **back-office sem dado sensível**: avisar o operador no Telegram/e-mail, sincronizar a lista de espera, gerar planilhas de acompanhamento do piloto.
- **Por quê:** no n8n, escalonamento com cancelamento, idempotência e consentimento por envio viram lógica espalhada em nós; a migração para a Fase 2 seria uma reescrita. Em código, a Fase 1 → 2 é trocar o adapter.
- **Exceção aceitável:** se o fundador não programar e não tiver dev, a Fase 1 pode ser n8n, **com a regra de que tudo será jogado fora** e de que nenhum dado de saúde entra nela.
- **Consequências:** a primeira mensagem sai ~1–2 semanas depois do que sairia com n8n, em troca de zero reescrita no piloto oficial.

### ADR-08. Multi-tenancy por linha e vertentes como pacotes de conteúdo
- **Decisão:**
  - **Tenant** = marca/vitrine com número(s) próprio(s) de WhatsApp (WABA ou `phone_number_id`), domínio do PWA, identidade visual e termos. **Profissional** pertence a um tenant; usuário pertence a um tenant e a uma vertente.
  - **Isolamento:** banco e schema compartilhados, `tenant_id` em todas as tabelas, **RLS no Postgres** com o `tenant_id` setado por transação a partir do `TenantContext`. O painel do profissional ainda filtra por `VINCULO` ativo (ele só vê quem consentiu).
  - **Pacote de conteúdo** (YAML versionado no git, carregado em `PACOTE_CONTEUDO`): tom e persona (ex.: "Tê" acolhedora × coach energético), todos os textos por chave, recursos ligados (`checkin_med: false` na vertente Estudo), parâmetros de regras (máx. de toques, teto diário, horário padrão), templates da Meta por chave, rodapés legais e **se a vertente trata dado de saúde** (o que liga ou desliga os consentimentos correspondentes).
  - Na V2, o painel do profissional permite sobrescrever parte do pacote (rotinas-modelo, textos de incentivo) dentro de limites.
- **Alternativas:** schema por tenant (migrações N vezes, sem ganho real nessa escala); banco por tenant (só para um B2B grande que exija).
- **Consequências:** lançar uma vertente = escrever um pacote + registrar número/templates + landing. Testes de RLS obrigatórios no CI (tentar ler dados de outro tenant tem de falhar).

### ADR-09. Segurança e LGPD por desenho
- **Decisão:**
  - **Criptografia:** TLS em tudo; disco cifrado (padrão do provedor); **envelope encryption por usuário** nos campos sensíveis (DEK por usuário, cifrada por chave mestra no KMS da AWS sa-east-1 ou no Supabase Vault); tokens OAuth do Google cifrados.
  - **Consentimento granular:** finalidades `servico`, `saude`, `relatorio_profissional`, `aliado`, `pesquisa`, `agenda`, cada uma com versão do termo, data e revogação. `ConsentPolicy.can()` é chamada pelo motor de regras e pelos relatórios (enforcement no backend).
  - **Direitos do titular por mensagem:** MEUS DADOS (export JSON/PDF por link que expira), APAGAR (destrói a DEK na hora, remove linhas em até 24 h; backups expiram em ≤ 30 dias), PAUSAR, PARAR.
  - **Minimização:** áudio processado em memória e descartado (nunca em storage nem em log); conversa bruta não persistida; logs com `user_id` pseudônimo e sem texto de mensagem.
  - **Acesso:** MFA no painel; o profissional vê só vínculos ativos; trilha de auditoria de acessos a relatório; segredos em gerenciador (Fly secrets/Doppler); princípio do menor privilégio no banco (papel da app sem `BYPASSRLS`).
  - **Documentos:** RIPD, registro de operações, DPAs (Meta, LLM, transcrição, hospedagem, PSP), política de retenção, plano de resposta a incidentes (comunicação à ANPD), revisão de segurança leve antes do piloto oficial.
- **Consequências:** custo de desenvolvimento um pouco maior no início, mas é exatamente o que viabiliza o canal clínico e o B2B.

### ADR-10. Observabilidade enxuta e sem PII
- **Decisão:** logs estruturados (pino) com redator de PII → Better Stack ou Grafana Cloud (plano gratuito no início [verificar limites]); **Sentry** para erros (com `beforeSend` que remove corpo de mensagem); uptime check do webhook e do worker; **métricas de negócio e custo direto no Postgres** (views: envios por canal e tipo, custo estimado por ativo, taxa de Fiz, latência de fila, D7/D30) exibidas em um painel interno simples (Metabase self-host ou página admin). OpenTelemetry só quando houver mais de um serviço.
- **Alertas acionáveis (no celular do fundador):** fila atrasada > 2 min; taxa de erro de envio > 2%; webhook sem tráfego há 30 min em horário ativo; alerta de crise (sempre); custo diário acima do orçamento; número de WhatsApp com qualidade rebaixada.
- **Sem analytics de terceiros com dado de saúde** (nada de Mixpanel/GA no fluxo do paciente); o PWA usa contagem própria e anônima.

### ADR-11. Plano B de canal desde o MVP
- **Contexto:** banimento na Fase 1; possível restrição da Meta a assistentes de IA; custo dos templates.
- **Decisão:**
  1. **PWA com Web Push** entra no MVP como canal secundário (lembretes não críticos, histórico, Wrapped); o onboarding convida a instalar depois da primeira semana boa.
  2. **Identidade independente do canal** (`IDENTIDADE_CANAL`): e-mail ou login do PWA coletado cedo, para avisar se o número cair.
  3. **Número reserva aquecido** na Fase 1 e **dois números** (principal e contingência) por tenant na Fase 2.
  4. **Adapters de reserva prontos para ligar:** e-mail (já existe) e SMS/RCS (V2) ou Telegram (barato, sem restrição a IA) como canal de transição.
  5. **Posicionamento técnico e jurídico:** o produto é um serviço de lembretes e organização em que a IA é incidental (brain dump, quebra), não um "assistente de IA de uso geral". Isso reduz a exposição aos termos, mas **não dispensa o parecer jurídico** [verificar].
- **Consequências:** um runbook "canal caiu" com passos e mensagens prontas; teste de failover trimestral.

### ADR-12. Guarda de crise determinística, fora da IA
- **Decisão:** módulo isolado, primeiro na cadeia de todo inbound (texto e transcrição). Regras: lista de termos e expressões (com variações e erros de digitação), revisada por psicólogo parceiro e versionada; ao disparar, resposta fixa (CVV 188, SAMU 192, sugestão de procurar o profissional), pausa dos lembretes, alerta ao operador e registro de `EVENTO(tipo='crise')` sem o texto. O LLM nunca gera resposta a esse tipo de mensagem: se o roteador cair no fallback de IA, o texto passa pela guarda antes e depois.
- **Consequências:** falsos positivos são aceitos (custo: uma pausa indevida que o usuário desfaz com VOLTAR). A revisão humana do alerta não é atendimento: o operador não conduz a crise, só verifica se o protocolo foi entregue e se a pausa está correta.

---

## 5. Stack recomendada para um fundador sozinho: 3 caminhos

### 5.1 Composição

| Camada | A. Low-code | **B. Híbrido (recomendado)** | C. Código "nuvem completa" |
|---|---|---|---|
| Orquestração e domínio | n8n self-hosted (fluxos + Code nodes) | **Python + FastAPI, monólito modular com apps bem definidos** | Mesmo de B, em contêineres ECS |
| Fila e agendamento | n8n Wait/Cron + tabela de lembretes | **pg-boss no Postgres** | SQS + EventBridge Scheduler (ou pg-boss) |
| Banco | Supabase Pro (São Paulo) | **Supabase Pro (São Paulo)** | RDS PostgreSQL sa-east-1 (Multi-AZ no piloto oficial) |
| Compute | VPS em São Paulo (n8n + Evolution) | **Docker Compose em homeserver (Coolify) com Cloudflare Tunnel**; VPS só para Evolution na Fase 1 | ECS Fargate + ALB em sa-east-1 |
| Front-end | Página simples / Typebot para formulários | **Next.js com PWA + painel no mesmo app** | Igual a B, servido via CloudFront |
| Canal | Evolution → Meta Cloud API direto | **Evolution (F1) → Meta Cloud API direto (F2)**; 360dialog acima de ~500 ativos | Igual a B |
| IA | Nós de OpenAI/Anthropic no n8n | **SDK oficial do provedor atrás do `AIPort`** | Bedrock sa-east-1 quando houver modelos adequados [verificar] |
| Segredos e cifra | Credenciais do n8n | **Supabase Vault ou KMS + Fly secrets** | KMS + Secrets Manager |
| Observabilidade | Logs do n8n | **Sentry + Better Stack (free) + views no Postgres** | CloudWatch + Sentry |
| E-mail | SMTP | **Resend ou SES** | SES |

### 5.2 Custo mensal estimado em dinheiro [premissa; preços a verificar]

_Fixo = infraestrutura e ferramentas. Variável = Meta + IA + e-mail por ativo. Na Fase 1 (Evolution) não há tarifa da Meta. Referências de preço: Supabase Pro US$25/mês + compute extra; Meta pelo cálculo da planilha `custos_MVP_WhatsApp.xlsx` (~R$3,80 por ativo em escala)._

| Item | A. Low-code | **B. Híbrido** | C. Nuvem completa |
|---|---|---|---|
| Fixo, Fase 1 (≤ 100 usuários, Evolution) | R$110–180 (VPS + Supabase free/Pro) | **R$150–250** (VPS Evolution R$50 + Fly ~R$60 + Supabase Pro ~R$140) | R$600–900 (NAT, ALB, RDS dominam) |
| Fixo, piloto oficial (100 ativos, Meta) | R$220–300 | **R$200–300** | R$700–1.100 |
| Fixo, 2.000 ativos | R$500–900 (n8n em *queue mode* exige Redis e workers) | **R$500–750** (compute Supabase maior + 2–3 máquinas) | R$1.000–1.500 |
| Variável por ativo (Meta + IA + e-mail) | ~R$4,00 | **~R$4,00** | ~R$4,00 |
| **Custo total por ativo, 100 ativos** | ~R$6,2–7,0 | **~R$6,0–7,0** | ~R$11–15 |
| **Custo total por ativo, 2.000 ativos** | ~R$4,3–4,5 (com risco operacional) | **~R$4,25–4,40** | ~R$4,5–4,8 |
| Tempo até a 1ª mensagem real | 1–2 semanas | **3–4 semanas** | 6–8 semanas |
| Risco de reescrita na Fase 2 | Alto (provável reescrita) | **Baixo (troca de adapter)** | Baixo |
| Carga de operação para 1 pessoa | Média (n8n frágil em escala) | **Baixa** | Alta |

> Com 100 ativos, o custo por ativo fica acima da meta em todos os caminhos porque o fixo é diluído em pouca gente. Isso é esperado no piloto. A meta de ~R$4,60 vale a partir de ~1.000–2.000 ativos, e depende do teto inteligente (≤ 4–6 proativas/dia) e de parte dos lembretes migrar para push. Cada 10% de lembretes que saem por push em vez de template economiza ~R$0,30–0,40 por ativo [premissa].

### 5.3 Recomendação

**Caminho B (híbrido, código enxuto + serviços gerenciados em São Paulo).** Ele custa praticamente o mesmo que o low-code, elimina a reescrita entre a Fase 1 e a Fase 2 (a principal fonte de atraso e dívida no plano original) e mantém tudo em uma linguagem. É viável para um fundador que programe (ou trabalhe com assistente de código), porque o volume de código do MVP é modesto [premissa: ~6–9 mil linhas]. Se o fundador não programar, o caminho A serve para a Fase 1 com regra de descarte, e o B entra com um dev contratado para a Fase 2.

---

## 6. Requisitos não funcionais e como medir

| Categoria | Requisito | Meta | Como medir |
|---|---|---|---|
| **Latência** | ACK do webhook | p95 < 1 s; p99 < 2 s | Métrica de duração no Fastify; alerta se a Meta reenviar webhooks (retries) |
| | Resposta a botão/comando (do toque à mensagem no celular) | p95 < 3 s | `ENVIO.criado_em` − `EVENTO.em` do inbound; amostra manual semanal no celular de teste |
| | Brain dump por áudio (fim do áudio → lista para confirmar) | p95 < 20 s, com "processando..." se > 5 s | Spans do job de IA (download, STT, LLM) |
| | Pontualidade do lembrete | 95% enviados até 60 s após o horário; 99,9% até 5 min | `ENVIO.enviado_em` − `LEMBRETE.quando`; alerta de fila atrasada |
| **Disponibilidade** | Caminho de mensagem (webhook + workers + envio) | 99,5% ao mês (~3,6 h de indisponibilidade) | Uptime check externo a cada 1 min + *heartbeat* do worker |
| | Nenhum lembrete perdido | 0 jobs perdidos; reentrega idempotente | Reconciliação diária: lembretes vencidos sem `ENVIO` nem `skip` registrado |
| | Recuperação | RPO ≤ 5 min (PITR); RTO ≤ 4 h | Teste de restauração trimestral num banco descartável |
| **Custo** | Custo variável por ativo | ≤ R$4,60/mês em escala; ≤ R$6 no piloto (H6) | Soma de `ENVIO.custo_estimado` + faturas de IA/infra ÷ ativos do mês; conciliação mensal com a fatura da Meta |
| | Mensagens proativas por usuário | ≤ 4–6/dia, mediana ≤ 3 | Contagem por usuário/dia em `ENVIO` |
| | Gasto de IA | ≤ R$0,30 por ativo/mês | Tokens e minutos por chamada, registrados no módulo de IA |
| **Privacidade** | Áudio armazenado | 0 arquivos, 0 bytes | Auditoria automática do storage e dos logs (busca por mimetypes de áudio) |
| | PII em logs | 0 ocorrências | Scanner de regex (telefone, e-mail, CPF) sobre a amostra diária de logs; teste no CI |
| | Envio sem consentimento | 0 | Teste de integração: todo caminho de envio passa por `can()`; consulta de auditoria `ENVIO` × `CONSENTIMENTO` |
| | Atendimento ao APAGAR | DEK destruída em ≤ 1 min; linhas removidas em ≤ 24 h | Job de exclusão com evento de conclusão; relatório mensal |
| | Isolamento de tenant | 0 leituras cruzadas | Testes de RLS no CI + consulta periódica com papel de outro tenant |
| **Segurança** | Vulnerabilidades críticas abertas | 0 por mais de 7 dias | Dependabot/Renovate + `npm audit` no CI |
| **Crise** | Resposta do protocolo | 100% das mensagens com gatilho respondidas em < 5 s com o texto fixo | Teste de regressão com corpus de frases (positivas e negativas) a cada deploy; revisão mensal dos alertas |
| **Operabilidade** | Tempo do fundador em operação | ≤ 20% da semana (regra de corte da Etapa 4) | Registro semanal simples; alertas por semana |

---

## 7. Roadmap técnico por fase

| Fase | Duração [premissa] | Objetivo | Entregas técnicas | Critério de saída |
|---|---|---|---|---|
| **0. Concierge** | 2 semanas | Validar H1, H3–H5 sem código e aprender o tom | WhatsApp Business (app) operado à mão; planilha; roteiros que viram o **pacote de conteúdo v0**; rascunho do modelo de dados; landing com lista de espera | 20–30 pessoas usando; roteiros que funcionam documentados |
| **1. Validação (API não oficial)** | 4–6 semanas | Testar o hábito com automação real, sem dado de saúde | Monólito mínimo: `EvolutionAdapter`, onboarding com consentimento (`servico`, `pesquisa`), captura por texto e áudio, brain dump, lembretes escalonados com pg-boss, quebra de tarefa, sequência sem culpa, comandos de controle, guarda de crise, eventos e métricas; PWA mínimo opcional; n8n só para alertas | Gatilhos da seção 12: > 100 usuários, banimento ou sinal positivo em H1/H5. **Apagar os dados da fase** |
| **2. MVP / piloto oficial** | 6–8 semanas | Piloto com clínicos e dado de saúde (H2–H7) | `MetaCloudAdapter` + templates aprovados; consentimentos `saude`, `relatorio_profissional`, `agenda`; check-ins de medicação e humor; cifra por usuário + APAGAR com crypto-shred; relatório semanal (link com expiração) e painel mínimo do profissional; Google Agenda só leitura (verificação do Google iniciada no começo); **PWA com push como canal secundário**; Pix (manual → PSP); observabilidade e alertas; RIPD, DPAs, revisão de segurança | 60–100 pacientes, 8–15 clínicos; RNFs medidos; custo por ativo medido (H6); decisão sobre a V2 |
| **3. Multi-vertente** | 2–3 meses após o piloto | Abrir vitrines sem fork: psicólogos/TOs e estudo | Painel do profissional *self-service* (convites, rotinas-modelo, relatórios); edição limitada de pacotes; **tenant por marca/número**; vertente Estudo (sem dado de saúde); aliado familiar; Wrapped mensal; cobrança por profissional/aluno ativo; testes de RLS reforçados | Regra de corte da Etapa 4: ≥ 50% dos profissionais pagando o 2º mês; suporte ≤ 20% da semana |
| **4. Escala** | Contínuo (> 2.000 ativos) | Custo e robustez | Avaliar 360dialog; réplicas de leitura; nudging adaptativo (bandit) com guarda de culpa; adapter SMS/RCS; inferência no Brasil (Bedrock sa-east-1) se disponível; separar a transcrição em serviço próprio se a carga pedir; laboratório fitness com marca neutra | RNFs mantidos com 10x o volume; custo ≤ R$4,60 |

**Sequência de construção dentro da Fase 1 (sugestão):** semana 1: modelo de dados, tenancy, `ChannelPort` + `EvolutionAdapter`, guarda de crise e comandos → semana 2: onboarding, consentimento, captura por texto, lembretes com escalonamento → semana 3: áudio + IA (brain dump, quebra), sequência, eventos → semana 4: métricas, alertas, teste com 10 conhecidos → semanas 5–6: ajustes e ampliação para até 100 usuários.

---

## 8. Riscos técnicos e mitigação (resumo)

| Risco | Mitigação na arquitetura |
|---|---|
| Banimento do número (Fase 1) | Número reserva, `IDENTIDADE_CANAL` com e-mail, aviso pronto, adapter trocável |
| Meta restringir assistentes de IA | IA incidental, PWA/push, adapters de reserva, parecer jurídico [verificar] |
| Custo de templates acima do previsto | Teto inteligente, seletor de canal com push, check-in matinal único (13.3 do plano), custo por envio registrado e alertado |
| Bug de RLS vazar dados entre tenants | Testes no CI, papel sem `BYPASSRLS`, revisão antes de cada vertente nova |
| LLM alucinar tarefas | Confirmação obrigatória com botões antes de gravar; schema estrito |
| Falha de agendamento silenciosa | Reconciliação diária, alerta de fila, heartbeat |
| Dependência de um único operador | Runbooks curtos, infraestrutura gerenciada, deploy reprodutível, backups testados |

---

## Arquivos deste pacote

- `motor_arquitetura.md` (este documento)
- `01_visao_geral.png`: esquema visual geral
- `02_c4_contexto.png`: C4 nível 1
- `03_c4_conteineres.png`: C4 nível 2
- `04_c4_componentes.png`: C4 nível 3 (Engagement Engine)
- `05_sequencia_lembrete.png`: fluxo de uma mensagem
- `06_modelo_dados.png`: C4 nível 4 (modelo de dados)

_Pendências [verificar]: preços atuais de Supabase (compute SP), Fly.io `gru`, transcrição (OpenAI/Groq), LLM alternativo; disponibilidade de modelos no Bedrock sa-east-1; termos do WhatsApp Business de 15/01/2026 e situação do Cade; limites de usuários de teste do Google para app não verificado; planos gratuitos de Better Stack/Sentry._
