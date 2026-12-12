# Card: esqueleto de estrutura e arquitetura do backend Python

_Planejamento de 11/12/2026. Nada de código aqui. Legenda: [I] inferência, [verificar] confirmar, [ctx7] conferido na documentação oficial pelo Context7 nesta data._

**Decisões do Joel já tomadas (11/12), incorporadas abaixo:**
1. ORM e migrações: **SQLAlchemy 2 + Alembic**.
2. Cronograma: **go-live da base em 17/12**, beta de 17 a 20/12, congelamento em 20/12 (substitui as datas da F1 em `docs/etapa8_implementacaoMVP.md` §2).
3. A bateria do dia sai da P0 e vai para a P1, atrás de flag (afeta `openspec/changes/desafio-ano-novo-2027/design.md` §1; não afeta este card).
4. O painel Next.js (ADR 0014) fica para janeiro. Até lá, configuração e flags por variável de ambiente ou tabela SQL; o esqueleto tem só API e worker.
5. **Respostas às perguntas da §7 (11/12, "sim em todas as recomendações"):** CI no GitHub Actions bloqueando merge sem gates verdes; uv + ruff + mypy estrito + import-linter; worker sem `/health` HTTP (usa `procrastinate healthchecks` + heartbeat externo, o que muda `deploy_homeserver_coolify.md` §2 item 4); ADR novo que refina as ADRs 0003, 0004, 0006, 0007 e 0008 sem editá-las; testes de integração com o Postgres do `compose.dev.yml`; Python 3.13; eco de teste atrás da flag `eco_ativo`, limitado ao remetente autorizado e a `teste-wa-<nonce>`; enfileirar depois do commit com reentrega de pendentes (ADR 0024).
6. **Ainda em aberto:** banco da Evolution (pergunta 5 da §7: schema separado no Supabase, Postgres local ou sem banco). Resolver na S14 ou antes, conforme o que a versão da Evolution exigir [verificar]; não bloqueia S0 a S12.
7. **Chip pronto** (Joel, 11/12): S14 pode parear o QR assim que o Coolify estiver configurado.

**Status: card fechado em 11/12/2026**, pronto para o router, com a pendência 6 acima.

## 1. Objetivo e fora de escopo

**Objetivo:** um repositório Python que instala, passa nos gates (lint, tipos, fronteiras, testes), migra o banco, sobe `api` + `worker` + `evolution` + `redis` no Docker Compose e recebe um webhook da Evolution, deduplica e entrega a uma tarefa da fila. Serve de base para a primeira feature vertical ("me lembra de X às 19h").

**Fora de escopo:** qualquer regra de negócio (onboarding, crise, captura, lembretes, 3 toques, comandos), prompts, textos da Tehia, painel Next.js, Grafana, Cloudflare Tunnel, backup. Os módulos de negócio nascem **vazios** (só pastas e `__init__.py`); um módulo `_referencia` mostra o padrão completo com um agregado neutro.

## 2. Tradução das ADRs 0002–0008 para Python

| ADR (TS) | Em Python | Por quê |
|---|---|---|
| 0002 módulo por agregado, fluxos multiagregado em `app/` | `tehia/modulos/<modulo>/<agregado>/` e `tehia/modulos/<modulo>/app/` | mesma regra, nomes em pt-BR |
| 0003 comando por caso de uso + ORM; consulta `.query.ts` devolvendo DTO | comando: caso de uso + repositório (SQLAlchemy ORM). Consulta: `providers/<nome>_query.py` (Protocol) + DTO; implementação com SQL (`text()`) | separação igual; SQL cru nas leituras |
| 0004 entidade com `props`, `get name()` e `get $name()`, erros reunidos | `@dataclass(frozen=True, slots=True)` `<Entidade>Props` com valores simples; `@property nome` devolve o simples; `@property nome_vo` devolve o objeto de valor (`$` não existe em Python); `Entidade.criar(...) -> Resultado[Entidade, list[Erro]]` | `nome_vo` é o equivalente legível de `$name` |
| 0005 relação só por id entre agregados | ids tipados com `typing.NewType` (`UsuarioId = NewType("UsuarioId", UUID)`) | mypy impede trocar um id por outro |
| 0006 consulta de outro agregado por interface em `providers/` | `typing.Protocol` em `providers/`, DTO `frozen dataclass` com só o necessário; implementação em `infra/` do próprio módulo, lendo a tabela direto | módulo nunca importa outro módulo (import-linter) |
| 0007 caso de uso implementa interface do `shared`, construtor só com portas, `In`/`Out` no mesmo arquivo, comando devolve `void` | `class CasoDeUso(Protocol[In, Out])` em `tehia/shared/caso_de_uso.py`; `AgendarLembreteIn`/`Out` como `frozen dataclass` no mesmo arquivo; comando devolve `Resultado[None, list[Erro]]` | `void` vira `None`; erro esperado não é exceção |
| 0008 orquestrador, `Result` e `validator` do shared | `Resultado = Ok[T] \| Err[E]` (união de dataclasses, com `match`) e `validar(*resultados) -> Resultado[tuple, list[Erro]]` que reúne os erros | biblioteca própria e pequena: sem plugin de mypy, sem dependência |

**Regras transversais propostas:**
- **Pydantic só na borda** (HTTP, settings, validação da saída do LLM, payload da Evolution). Domínio, casos de uso, `In`/`Out` e DTOs usam `dataclasses` da stdlib. Motivo: domínio sem framework (gate de import-linter).
- **Portas = `typing.Protocol`**, com herança explícita nos adaptadores para o mypy acusar divergência cedo.
- **Portas compartilhadas** (canal, fila, IA, transcrição, configuração, relógio) ficam em `tehia/shared/portas/`, porque são reaproveitadas por vários módulos (ADR 0007 permite contrato compartilhado quando há reuso). Portas específicas (repositório, queries) ficam em `providers/` do agregado.
- **Exceção só para falha de infraestrutura** (banco fora, timeout); erro de negócio/entrada é `Err`.
- **Composição** (instanciar adaptadores e injetar nos casos de uso) só em `tehia/apps/*/composicao.py`.

**Porta do canal (antecipando F1 e `design.md` §2 do desafio):**
`async CanalPort.enviar_texto(destino, texto) -> Resultado[ReciboEnvio, ErroCanal]`, `async CanalPort.perguntar(destino, pergunta_id, texto, opcoes: tuple[str, ...]) -> Resultado[ReciboEnvio, ErroCanal]` (2 a 4 opções; operações de envio são assíncronas por dependerem de I/O; o adaptador escolhe enquete, botões ou texto numerado) e `normalizar(payload) -> MensagemRecebida | RespostaOpcao | Ignorada`. `MensagemRecebida(canal, id_externo, remetente, tipo: texto|audio, texto, encaminhada, recebida_em)`. Capacidades do canal como no motor (`motor_arquitetura.md` ADR-02).

**Árvore proposta:**
```
theia/
├─ pyproject.toml              # deps, ruff, mypy, pytest, import-linter num só lugar
├─ uv.lock / .python-version   # ambiente reprodutível (Python 3.13 [verificar suporte das libs])
├─ alembic.ini                 # version_locations inclui procrastinate.contrib.alembic:versions
├─ Dockerfile                  # uma imagem, dois comandos (api e worker)
├─ docker-compose.yml          # o que o Coolify sobe (api, worker, migrar, evolution, redis)
├─ compose.dev.yml             # só dev/teste: postgres local
├─ .env.example                # nomes das variáveis, sem valores
├─ Makefile                    # `make verificar` roda todos os gates na ordem
├─ migrations/
│  ├─ env.py                   # async + psycopg; exclui tabelas procrastinate_ do autogenerate
│  └─ versions/                # revisões com SQL explícito em op.execute (upgrade e downgrade)
├─ src/tehia/
│  ├─ shared/                  # núcleo sem I/O: Resultado, Erro, validar, Entidade, ValorObjeto, CasoDeUso, ids, tempo (dia_local)
│  │  └─ portas/               # canal.py, fila.py, ia.py, transcricao.py, configuracao.py, relogio.py
│  ├─ modulos/
│  │  ├─ _referencia/nota/     # exemplo completo: dominio/, casos_de_uso/, providers/, infra/ + testes
│  │  ├─ usuarios/             # onboarding, consentimento, fuso (vazio)
│  │  ├─ crise/                # guarda fixa, sem IA (vazio)
│  │  ├─ comandos/             # APAGAR, PAUSAR, VOLTAR, AJUDA (vazio)
│  │  ├─ captura/              # texto/áudio → LLM → confirmação (vazio)
│  │  ├─ lembretes/            # agendamento e 3 toques (vazio)
│  │  └─ conversa/             # roteador de entrada e perguntas abertas (vazio)
│  ├─ adaptadores/             # I/O de fora do domínio, um por porta
│  │  ├─ evolution/            # CanalPort (httpx) + normalizador de payload
│  │  ├─ procrastinate/        # FilaPort + definição do App e das tarefas (só aqui importa procrastinate, ADR 0010)
│  │  ├─ openrouter/           # IAPort (vazio no esqueleto, só a classe)
│  │  ├─ groq/                 # TranscricaoPort (vazio no esqueleto)
│  │  ├─ configuracao/         # ConfiguracaoPort: env + tabela `configuracoes`
│  │  └─ banco/                # engine async, sessão, unidade de trabalho
│  ├─ observabilidade/         # structlog JSON com lista de campos permitidos
│  └─ apps/
│     ├─ api/                  # FastAPI: main.py (lifespan), rotas/health.py, rotas/webhook_evolution.py, composicao.py
│     └─ worker/               # app do Procrastinate, tarefas registradas, heartbeat, composicao.py
└─ tests/
   ├─ unit/                    # sem banco nem rede (shared, _referencia, normalizador)
   ├─ integracao/              # Postgres real (marcador `integracao`)
   ├─ contrato/                # mesmo teste roda contra o fake e o adaptador de cada porta
   └─ fakes/                   # FakeCanal, FakeFila, FakeRelogio, FakeConfiguracao
```
Organização interna de um agregado: `dominio/` (valores e entidade), `casos_de_uso/` (um arquivo por caso, com `In`/`Out`), `providers/` (Protocols de repositório e queries + DTOs), `infra/` (modelo SQLAlchemy, repositório, implementação das queries). `infra/` pode importar SQLAlchemy; nada no módulo importa FastAPI, Procrastinate, httpx ou outro módulo.

## 3. Decisões de infraestrutura

Decidido pelo Joel: **SQLAlchemy 2 + Alembic.** Como aplicar (recomendação deste card):
- Driver único **psycopg 3** para SQLAlchemy (`postgresql+psycopg://`, async seleciona sozinho) e Procrastinate (`PsycopgConnector`). [ctx7: SQLAlchemy dialeto psycopg; Procrastinate]
- Migrações em **SQL explícito** dentro das revisões Alembic (`op.execute`), com `downgrade` real; atende "migrações em SQL" da etapa8 §2. O ORM declarativo fica em `infra/` como modelo de persistência, mapeado à mão para a entidade.
- Tabelas da fila pelo **Alembic**: `version_locations = %(here)s/versions procrastinate.contrib.alembic:versions`, `alembic upgrade heads`, e `include_name` no `env.py` para o autogenerate não apagar `procrastinate_*`. [ctx7: Procrastinate, howto/production/migrations]
- `alembic check` no gate, para provar que modelos e migrações batem. [ctx7: Alembic ≥ 1.9]

Decisões ainda abertas (opções → recomendação → consequência):

| Tema | Opções | Recomendação | Consequência |
|---|---|---|---|
| Pacotes | pip+venv · poetry · **uv** | uv (`uv sync --locked`, `uv run`) | lock único, rápido no Docker; mais uma ferramenta para o Joel |
| Lint/format | ruff · black+flake8 | ruff (`check` + `format`), regras `E,F,I,UP,B,S,ANN,DTZ,T20,PT,ASYNC,TID` | `ANN401` proíbe `Any` em anotação; `DTZ` proíbe datetime ingênuo |
| Tipos | **mypy --strict** · pyright strict | mypy strict + `disallow_any_explicit`, `disallow_any_generics`, plugin `pydantic.mypy` | tipagem forte checada no CI; pyright fica opcional no editor |
| Testes | pytest + pytest-asyncio · anyio; banco: testcontainers · Postgres do `compose.dev.yml` | pytest + pytest-asyncio; Postgres 16 do compose.dev (um contêiner só) e `procrastinate.testing.InMemoryConnector` nos unitários [ctx7] | mais leve na VM (4 CPUs); testes de integração exigem `docker compose up postgres` |
| Config | pydantic-settings · os.environ | `BaseSettings` com `SettingsConfigDict(env_file=".env")` e `SecretStr` para chaves [ctx7] | segredos só no Coolify; `.env` fora do git |
| Flags sem painel | env · **tabela SQL** | porta `ConfiguracaoPort`; adaptador lê `configuracoes` (chave, valor JSONB, alterado_em) com cache de 30 s e cai para env; script `python -m tehia.cli config set CHAVE VALOR` | liga/desliga sem deploy (pedido do `design.md`, plano de migração); o painel de janeiro só ganha telas |
| Logs sem PII (ADR 0013) | stdlib JSON · structlog | structlog JSON no stdout, processador com **lista de campos permitidos** (ids, tipo de evento, latência); o resto é descartado [verificar API do processador no ctx7 `/hynek/structlog`] | lista permitida é mais segura que lista de bloqueio; Grafana coleta depois |
| Fuso / dia_local | naive · **UTC sempre** | `timestamptz` em UTC; `usuarios.fuso` IANA (padrão `America/Sao_Paulo`); `dia_local(instante, fuso)` em `shared/tempo.py`; `RelogioPort` para testes | periódicos com `@app.periodic(cron=..., tzinfo=...)` [ctx7]; atenção a DST citada na doc |
| Dedupe de webhook | memória · **tabela** | `mensagens_recebidas(canal, id_externo, recebida_em)` com `UNIQUE`; `INSERT ... ON CONFLICT DO NOTHING`; tarefa enfileirada com `queueing_lock=id_externo` [ctx7]; limpeza periódica após 7 dias | resposta ao webhook < 2 s (motor §2.2); nenhum texto guardado na tabela |
| Fila: agendar e cancelar por chave | `queueing_lock` · tabela de mapeamento | Procrastinate cancela **por id do job** (`cancel_job_by_id_async`) [ctx7]; o adaptador guarda `agendamentos(chave UNIQUE, job_id)` e `cancelar(chave)` busca o id | chave do domínio `lembrete:{id}:toque:{n}` (motor ADR-03) sem o domínio ver ids da fila |
| Enfileirar e transação | mesma transação · **depois do commit** | depois do commit; tarefa idempotente relê o estado no domínio; reconciliação periódica reagenda o que faltar (cobre também a recuperação de até 2 h do deploy §5) | sem acoplar a sessão do SQLAlchemy ao conector da fila; prepara o Celery (ADR 0010) |
| Worker healthcheck | `/health` HTTP no worker · comando | `procrastinate healthchecks` no healthcheck do Docker [ctx7] + tarefa periódica que pinga o monitor externo a cada minuto | diverge do deploy §2 item 4 (`/health` no worker); ver pergunta 3 |

## 4. ADRs novos a escrever (formato MADR, skill `nova-adr`)

| Nº | Título | Decisão em 1 linha |
|---|---|---|
| 0015 | usar-sqlalchemy-2-e-alembic-com-migracoes-em-sql | ORM nos comandos, SQL nas consultas, revisões Alembic com SQL explícito e as da Procrastinate no mesmo histórico |
| 0016 | traduzir-as-regras-de-codigo-para-python | Protocol, dataclasses congeladas, `Resultado`, `nome`/`nome_vo`, `providers/*_query.py`; refina 0003, 0004, 0006, 0007 e 0008 |
| 0017 | usar-uv-ruff-e-mypy-estrito | uv para ambiente, ruff para lint/format, mypy strict sem `Any` |
| 0018 | verificar-fronteiras-com-import-linter | contratos de independência entre módulos e proibição de frameworks no domínio, no CI |
| 0019 | testar-com-pytest-e-postgres-real | unitários com fakes, integração com Postgres do compose, testes de contrato por porta |
| 0020 | configurar-por-porta-com-tabela-e-ambiente | flags e configuração em tabela SQL + env até o painel de janeiro |
| 0021 | registrar-logs-com-lista-de-campos-permitidos | structlog JSON, só campos permitidos |
| 0022 | guardar-instantes-em-utc-e-calcular-o-dia-local | UTC no banco, fuso por usuário, relógio como porta |
| 0023 | deduplicar-webhooks-e-processar-em-tarefa | dedupe por id externo, resposta imediata, processamento na fila |
| 0024 | enfileirar-depois-do-commit-com-reconciliacao | tarefas idempotentes, reagendamento periódico, cancelamento por chave |

## 5. Subtarefas (até ~2 h cada)

Gate geral (todas as subtarefas, a partir da S1): `make verificar` = `uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run lint-imports && uv run pytest -m "not integracao"`. Mais o gate de "sem Any": `! grep -rnw 'Any' src/`.

| # | Subtarefa | Arquivos | Aceite | Gate mecânico específico | Depende |
|---|---|---|---|---|---|
| S0 | ADRs 0015–0024 (rascunho Nemotron, auditoria Claude) | `docs/adrs/0015…0024` | seguem a 0001; status `proposed` até o Joel aceitar | `grep -L '^status:' docs/adrs/00{15..24}*.md` vazio | Joel aceita |
| S1 | Projeto e ferramentas | `pyproject.toml`, `uv.lock`, `.python-version`, `Makefile`, `src/tehia/__init__.py`, `.env.example`, `.gitignore` | `make verificar` verde com pacote vazio | `make verificar`; `git check-ignore .env` | — |
| S2 | Núcleo `shared` | `shared/resultado.py`, `erros.py`, `validar.py`, `entidade.py`, `valor.py`, `caso_de_uso.py`, `ids.py`, `tempo.py` + `tests/unit/shared/` | `validar` reúne todos os erros; `dia_local` correto na virada do dia em São Paulo | `uv run pytest tests/unit/shared -q` e `uv run mypy --strict src/tehia/shared` | S1 |
| S3 | Módulos vazios, `_referencia` e contratos de fronteira | `modulos/*/__init__.py`, `modulos/_referencia/nota/**`, seção `[tool.importlinter]` | `_referencia` tem VO, entidade, caso de uso com `In`/`Out`, repositório Protocol, query + DTO, fakes e testes (criação válida, erros reunidos, comportamento) | `uv run lint-imports` verde; Claude injeta `import fastapi` em `_referencia/nota/dominio` e `from tehia.modulos.lembretes import x` em `captura` e o comando precisa **falhar** | S2 |
| S4 | Portas compartilhadas + fakes + testes de contrato | `shared/portas/*.py`, `tests/fakes/*.py`, `tests/contrato/*.py` | `CanalPort` com `enviar_texto`, `perguntar`, `normalizar`; `FilaPort` com `enfileirar`, `agendar(chave, quando)`, `cancelar(chave)`; `ConfiguracaoPort`, `IAPort`, `TranscricaoPort`, `RelogioPort` | `uv run pytest tests/contrato -q` (contra fakes) | S2 |
| S5 | Config e logs | `apps/…/settings.py` ou `tehia/settings.py`, `observabilidade/logs.py`, testes | chave em `SecretStr` nunca aparece em `repr`; log com telefone ou texto sai sem eles | `uv run pytest tests/unit/observabilidade -q` (teste que captura stdout e procura telefone e texto) | S1 |
| S6 | Banco e Alembic | `adaptadores/banco/*.py`, `alembic.ini`, `migrations/env.py`, `migrations/versions/0001_base.py` (`mensagens_recebidas`, `configuracoes`, `agendamentos`), `compose.dev.yml` | upgrade e downgrade limpos, incluindo as tabelas da Procrastinate | `docker compose -f compose.dev.yml up -d --wait postgres && uv run alembic upgrade heads && uv run alembic check && uv run alembic downgrade base && uv run alembic upgrade heads` | S1, S5 |
| S7 | Adaptador da fila (Procrastinate) | `adaptadores/procrastinate/app.py`, `fila.py`, `tests/integracao/test_fila.py` | agenda no futuro, cancela pela chave (job fica `cancelled`), chave repetida não duplica | `uv run pytest -m integracao tests/integracao/test_fila.py`; `grep -rn procrastinate src/tehia/modulos` vazio | S4, S6 |
| S8 | Adaptador da Evolution | `adaptadores/evolution/cliente.py`, `normalizador.py`, `tests/unit/evolution/fixtures/*.json` | normaliza texto, áudio, encaminhada e ignora o resto; `perguntar` envia texto numerado (enquete fica para a P0 do desafio) | `uv run pytest tests/unit/evolution tests/contrato -q` com `httpx.MockTransport` | S4; payload real do Joel (S12) para fixar |
| S9 | Configuração em tabela + CLI | `adaptadores/configuracao/*.py`, `tehia/cli.py` | lê tabela, cai para env, cache de 30 s; `config set` grava e registra `alterado_em` | `uv run pytest -m integracao tests/integracao/test_configuracao.py` | S4, S6 |
| S10 | API | `apps/api/main.py` (lifespan), `rotas/health.py`, `rotas/webhook_evolution.py`, `composicao.py` | `/health` testa o banco; webhook valida a `apikey` compartilhada, deduplica e enfileira `processar_mensagem`; mesmo `id_externo` duas vezes = 1 job; resposta em < 2 s | `uv run pytest -m integracao tests/integracao/test_api.py` com `TestClient` em `with` (lifespan) [ctx7] | S5, S6, S7, S8 |
| S11 | Worker | `apps/worker/app.py`, `tarefas.py`, `composicao.py` | `processar_mensagem` carrega a mensagem pendente e chama `ProcessadorEntrada.executar(entrada)`; a implementação temporária de teste só ecoa `teste-wa-<nonce>` para um JID individual permitido quando `eco_ativo` está ligado; não responde texto livre. MC-17 troca só a composição, sem mudar a assinatura da tarefa; o motor real deve executar a guarda de crise antes de qualquer fluxo geral. Heartbeat periódico para a URL do monitor | `uv run pytest tests/unit/worker -q` com `InMemoryConnector` [ctx7] | S7, S9 |
| S12 | Docker e Compose | `Dockerfile`, `docker-compose.yml`, `.dockerignore` | api, worker, `migrar` (one-shot `alembic upgrade heads`), evolution, redis; healthchecks; produção sem portas publicadas de evolution e redis (overlay de dev expõe Evolution somente em `127.0.0.1`) | `docker compose config -q`; `docker compose -f docker-compose.yml -f compose.dev.yml up -d --build --wait`; `curl -fsS localhost:8000/health` | S10, S11 |
| S13 | CI no GitHub Actions | `.github/workflows/verificar.yml` | roda `make verificar` + integração com serviço Postgres a cada push/PR | workflow verde no PR (`gh pr checks`) | S12; Joel (pergunta 1) |
| S14 | Fumaça de ponta a ponta | nenhum arquivo novo | "oi" no número da Tehia volta "oi"; payload real salvo como fixture sem dado pessoal | evidência no PR: log com `evento=mensagem_recebida` e `evento=mensagem_enviada` | S12; **Joel** (QR, Coolify) |

**Paralelismo:** depois de S1, rodam juntas S2 e S5; depois de S2, rodam juntas S3, S4 e S0. Depois de S4+S6, rodam juntas S7, S8 e S9. S10 → S11 → S12 → S13/S14 são sequenciais. Pico de 3 a 4 workers (dentro do limite da VM). **Testes de integração em um worker por vez** (um Postgres só).
**Dependem do Joel:** S0 (aceite), S13 (decidir CI), S14 (parear QR e configurar o Coolify). Estimativa [I]: ~26 h de worker; com paralelismo, 2 dias corridos (12–13/12), deixando 14–16/12 para a feature vertical antes do go-live de 17/12.

## 6. Docker Compose e Coolify

Entra no esqueleto (alinhado a `docs/deploy_homeserver_coolify.md` §1 e §2):
- `api`: uvicorn `tehia.apps.api.main:app`, porta 8000 só na rede interna, healthcheck `/health`, `restart: unless-stopped`.
- `worker`: mesma imagem, comando `procrastinate --app=tehia.adaptadores.procrastinate.app.app worker`, healthcheck `procrastinate healthchecks`.
- `migrar`: one-shot `alembic upgrade heads`; api e worker com `depends_on: condition: service_completed_successfully` [verificar suporte no Coolify].
- `evolution`: imagem oficial com tag fixa [verificar tag v2 atual], volume nomeado `evolution_instances`, webhook para `http://api:8000/webhook/evolution`, sem porta publicada.
- `redis`: `redis:7-alpine`, sem porta publicada.
- Variáveis só no Coolify: `DATABASE_URL` (Supabase, conexão direta ou pooler em modo sessão, ADR 0009), `EVOLUTION_API_KEY`, `WEBHOOK_APIKEY`, `CHAVE_MESTRA`, `HEARTBEAT_URL`, chaves de LLM/transcrição (até o painel).
- `compose.dev.yml` (fora do Coolify): `postgres:16` para dev e testes [verificar versão do Postgres do Supabase].

Fica fora: painel Next.js (janeiro, decisão 4), Grafana e coletor de logs, `cloudflared`, Postgres de produção (Supabase), backup (card próprio do endurecimento).

## 7. Riscos e perguntas ao Joel

**Riscos:**
- Prazo: go-live em 17/12 com o esqueleto ainda por fazer; se S10–S12 atrasarem, o primeiro corte é S9 (flags ficam só no env) e S13 (CI).
- A Evolution v2 exige banco próprio [verificar]; se exigir, compete com o Supabase ou pede um Postgres local com volume.
- Sem CI, um push quebrado na `main` vai direto para produção pelo Coolify.
- O formato do payload da Evolution (voto de enquete, `isForwarded`) só se confirma com o número real (S14).
- Workers grátis podem inventar API das libs: todo uso de lib passa pelo ctx7 e pelos gates.

**Perguntas (respostas fechadas):**
1. Criar CI no GitHub Actions bloqueando merge na `main` sem gates verdes? (sim/não)
2. Aceitar uv + ruff + mypy strict + import-linter como ferramentas (ADRs 0016–0018)? (sim/não)
3. Worker sem `/health` HTTP, usando `procrastinate healthchecks` + heartbeat externo, mudando o deploy §2 item 4? (sim/não)
4. As ADRs 0003, 0004, 0006, 0007 e 0008 citam TypeScript: (a) nova ADR 0016 que as refina, sem editá-las, ou (b) editar o texto delas?
5. Banco da Evolution: (a) schema separado no mesmo Supabase, (b) Postgres local no homeserver com volume, (c) sem banco, se a versão permitir?
6. Testes de integração com (a) Postgres do `compose.dev.yml` ou (b) testcontainers?
7. Python 3.13? (sim/não; não = 3.12)
8. Eco "oi → oi" ligado pela flag `eco_ativo` só até a feature vertical entrar? (sim/não)
9. Enfileirar depois do commit com reconciliação periódica (ADR 0024)? (sim/não)

## 8. Briefing para o router

**Nemotron Ultra (rascunho):** Escreva os ADRs 0015 a 0024 em pt-BR no formato de `docs/adrs/0001-usar-madr-para-as-decisoes.md`, status `proposed`, data 2026-12-11, `decision-makers: Joel`, com a decisão da tabela da seção 4 deste card e os argumentos das seções 2 e 3. A 0016 refina as 0003, 0004, 0006, 0007 e 0008 (tradução para Python) sem revogá-las. Não invente alternativas nem números; onde o card marca [verificar], mantenha a marca. Entregue só os arquivos.

**Muse Ember 1.1 (implementação e testes):** Implemente as subtarefas S1 a S12 deste card, uma por vez e na ordem do grafo de dependências, em `~/code/theia`, Python 3.13 com uv. Siga a árvore da seção 2 e as regras: domínio só com `dataclasses` e `typing.Protocol`, Pydantic e frameworks só em `adaptadores/` e `apps/`, nada de `Any`, erros de negócio como `Resultado`, nenhum módulo importa outro, nenhum módulo importa Procrastinate, nada de regra de negócio (os módulos de negócio ficam vazios; só `_referencia` tem exemplo). Antes de usar qualquer API de FastAPI, Procrastinate, SQLAlchemy, Alembic, pydantic-settings, structlog ou import-linter, consulte `ctx7 docs <id> "<pergunta>"` (ids: `/websites/fastapi_tiangolo`, `/procrastinate-org/procrastinate`, `/sqlalchemy/sqlalchemy`, `/websites/alembic_sqlalchemy_en`, `/pydantic/pydantic-settings`, `/hynek/structlog`, `/import-linter/import-linter`). Cada subtarefa só termina com o gate específico dela e o `make verificar` verdes. Não crie `.env`, não faça commit, não use `--no-verify`.

**Flint 1.1 (conserto):** Recebe a saída exata do gate que falhou (ruff, mypy, lint-imports, pytest, alembic ou docker compose) e o diff da subtarefa. Corrija a causa, sem `# type: ignore`, `noqa`, `Any`, `cast` para silenciar, sem afrouxar configuração do ruff/mypy/import-linter e sem apagar ou pular teste. Até 4 rodadas; se não fechar, devolva o diagnóstico.

**Claude audita (por subtarefa):** roda o gate específico e o `make verificar` ele mesmo, sem confiar no relato do worker; confere o diff-stat contra a lista de arquivos da subtarefa (nada fora dela); injeta as violações de fronteira da S3 e exige falha; `grep` por `Any`, `type: ignore`, `noqa`, `print(`, `datetime.now()` sem fuso e `import procrastinate` em `modulos/`; confere que nenhum segredo e nenhum `.env` entraram; no fim, roda a S12 completa e faz o commit (só depois do ok do Joel nas perguntas que bloqueiam).
