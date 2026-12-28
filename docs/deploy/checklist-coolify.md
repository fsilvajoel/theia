# Checklist: primeiro deploy em produção (Coolify)

Repo público: nada de IP, host, URL de painel, token ou telefone aqui. Os `<marcadores>` são preenchidos só no Coolify, GitHub ou nginx.

Ambientes: **produção** (Coolify + Supabase) e **dev** (máquina local, `compose.dev.yml`). Sem staging.

**Quem:** 🧑 só o dono · 🤖 agente pode fazer (no repo, com PR; merge só com ok).

**Decidido pelo dono:** CI/CD idêntico ao do projeto de referência, Coolify, nginx com o domínio do projeto, só produção e dev (com Postgres local) e banco em uma base Supabase já existente, limpa antes. Este guia substitui `docs/deploy_homeserver_coolify.md` no que divergir (build no Coolify, Cloudflare Tunnel).

**Tarefas:** `openspec/changes/deploy-*`. **Não depende da API publicada:** repo, ensaios no dev e preparação (2.1 a 2.5). **Publicação:** 2.6 a 2.8. **Depende da API publicada:** 2.9, 2.10 e seção 6.

## 1. Projeto de referência x Theia

Fluxo de referência (conferido nos workflows):

1. PR → `ci.yml`: job `static` (lint, tipos, fronteiras, audit informativo, gitleaks, aviso de PR > 400 linhas) e job `test`, em paralelo.
2. Push em `main`/`staging` (ou manual) → `deploy.yml`: `static`, `test` e `images` em paralelo. `images` publica no GHCR com as tags `<branch>` e `<sha>`.
3. Job `deploy` (só com os três verdes; GitHub Environment): `POST` no webhook do Coolify com `COOLIFY_WEBHOOK` e `COOLIFY_TOKEN`. Sem os secrets, avisa e termina sem erro.
4. Coolify: recurso Docker Compose, *Auto Deploy* desligado, só baixa imagem (`IMAGE_TAG`) e sobe. Nenhuma porta no host. Banco no Supabase. Migração roda na subida.

| Item | Referência | Theia hoje | Falta no repo (🤖) |
|---|---|---|---|
| Workflows | `ci.yml` (PR) + `deploy.yml` (push) | só `verificar.yml` (PR e push na `main`) | [ ] `ci.yml` e `deploy.yml` (só `main`, environment `production`) |
| Setup do CI | action composta `.github/actions/setup` | passos inline | [ ] action com uv + `uv sync --locked` |
| gitleaks, audit, tamanho do PR | sim | não | [ ] adicionar (audit: `pip-audit`, informativo) |
| Imagens | GHCR, tags branch e sha | Coolify teria de compilar (`build: .`) | [ ] job `images` → `ghcr.io/fsilvajoel/theia-api` |
| Dockerfile | `infra/deploy/Dockerfile`, usuário não root | raiz, roda como root, `uv` sem versão fixa | [ ] mover/copiar, `USER` não root, fixar `uv` |
| Compose de produção | `infra/deploy/docker-compose.yml` | raiz (serve também ao dev) | [ ] novo arquivo; o da raiz fica para dev |
| Imagem no compose | `image: …:${IMAGE_TAG:?}`, `pull_policy: always` | `build: .` em `api`, `worker`, `migrar`, `evolution-webhook` | [ ] os quatro usam a mesma imagem |
| Portas no host | nenhuma | `api` publica `8000:8000` | [ ] trocar por `expose` |
| Endurecimento | `no-new-privileges`, `cap_drop: ALL` | não | [ ] nos serviços da aplicação |
| Migração | na subida da API | serviço `migrar` (`alembic upgrade heads`) | nada; equivalente |
| Doc de deploy | `docs/dev/deploy.md` | doc antigo, outro desenho | [ ] atualizar após o primeiro deploy |

**Achados extras no código** (não são do fluxo, mas afetam produção):

- [ ] 🤖 FastAPI deixa `/docs`, `/redoc` e `/openapi.json` ligados. Desligar em produção (o nginx abaixo já bloqueia).
- [ ] 🤖 Variável **vazia** derruba a subida nos campos booleanos e numéricos. Ligar `env_ignore_empty=True` em `settings.py`.
- [ ] 🤖 `DATABASE_URL` sem `postgresql+psycopg://` funciona na migração e quebra a aplicação. Normalizar como em `url_migracao.py`.
- [ ] 🤖 Pool de conexões não é configurável (ver seção 4).
- [ ] 🤖 Limpeza diária das mensagens guardadas na Evolution (decisão 6 da onda 6, 30 dias): não encontrada no compose nem no código.
- [ ] 🤖 `HEARTBEAT_URL` é lida, mas nada a chama (card `openspec/changes/deploy-heartbeat-worker`).
- [ ] 🤖 Validar o compose de produção no CI (card `openspec/changes/deploy-compose-validacao-ci`).

## 2. Passo a passo (nesta ordem)

### 2.1. Decidir
- [ ] 🧑 Responder as perguntas da seção 7 (pelo menos 1 a 3).

### 2.2. Preparar o repo
- [ ] 🤖 Itens "Falta no repo" da seção 1 (card `openspec/changes/deploy-pipeline-producao`); `make verificar` e `docker compose -f infra/deploy/docker-compose.yml config -q` verdes.
- [ ] 🧑 Aprovar o PR e o merge na `main`.

### 2.3. Supabase (seção 4)
- [ ] 🧑 Indicar a base **já existente** que será a produção; conferir a região e guardar a senha (ou trocar por uma forte, letras e números) no cofre.
- [ ] 🧑 **Aceitar explicitamente** a limpeza (apaga tudo, sem volta) e só então limpar (seção 4). Nenhum agente executa sem esse aceite.
- [ ] 🧑 Desligar a Data API.
- [ ] 🧑 Montar a `DATABASE_URL`.

### 2.4. Chaves
- [ ] 🧑 Gerar, uma para cada, com `openssl rand -hex 32`: `AUTHENTICATION_API_KEY`, `WEBHOOK_APIKEY`, `CHAVE_MESTRA`, `EVOLUTION_DB_PASSWORD`. Não reaproveitar as de dev.
- [ ] 🧑 Criar chaves de produção no OpenRouter (com limite de gasto e política sem retenção de dados) e no Groq (Zero Data Retention).

### 2.5. GitHub e primeira imagem
- [ ] 🧑 *Settings → Environments*: criar `production`.
- [ ] 🤖 Primeiro `deploy.yml` na `main`: publica a imagem e pula o Coolify (secrets ainda ausentes).
- [ ] 🧑 No pacote do GHCR: visibilidade **Public** (ou `docker login ghcr.io` no servidor do Coolify com token `read:packages`).

### 2.6. Coolify
- [ ] 🧑 Projeto novo, ambiente `production`, recurso *Public Repository*, build pack **Docker Compose**.
- [ ] 🧑 Branch `main`, compose `/infra/deploy/docker-compose.yml`.
- [ ] 🧑 Cadastrar as variáveis (seção 3). Segredos marcados como tal. **Não criar variável vazia**; conferir as que o Coolify criar sozinho.
- [ ] 🧑 Domínio do serviço `api`: `http://<dominio-publico>:8000` (`http` porque o TLS termina no nginx). Domínio do serviço `portal` só ao publicar o [Bora junto](bora-junto.md): `http://<dominio-portal>:3000`. `evolution`, `redis`, `evolution-db` e `worker` sem domínio.
- [ ] 🧑 Desligar *Auto Deploy*.
- [ ] 🧑 Conferir os volumes `evolution_instances` e `evolution_db` (a sessão do WhatsApp mora neles).
- [ ] 🤖 `migrar` e `evolution-webhook` rodam uma vez e saem com código 0. Se o Coolify marcar a stack como não saudável, excluí-los do healthcheck do Coolify [verificar na versão instalada].
- [ ] 🧑 Criar token de API (permissão de deploy) e copiar a URL de deploy do recurso, usando o endereço público do webhook (o mesmo arranjo do projeto de referência).
- [ ] 🧑 No environment `production` do GitHub: secrets `COOLIFY_WEBHOOK` e `COOLIFY_TOKEN` (só o token, sem `Bearer`).

### 2.7. DNS, TLS e nginx (seção 5)
- [ ] 🧑 Criar o DNS de `<dominio-publico>`, emitir o certificado e a entrada no nginx.

### 2.8. Subir
- [ ] 🧑 Conferir flags: tudo `false` no primeiro deploy.
- [ ] 🧑 Rodar `deploy.yml` (manual). Acompanhar o `migrar` e os logs no Coolify.

### 2.9. Parear o WhatsApp
- [ ] 🧑 Usar número dedicado. Ele **não** pode estar pareado também no dev: os dois ambientes responderiam.
- [ ] 🧑 No *Terminal* do contêiner `api` (a instância já foi criada pelo `evolution-webhook`) [testar antes em dev]:

```sh
python - <<'PY'
import os, httpx
nome = os.getenv("EVOLUTION_INSTANCE") or "tehia"
r = httpx.get(f"http://evolution:8080/instance/connect/{nome}",
              headers={"apikey": os.environ["EVOLUTION_API_KEY"]}, timeout=30)
r.raise_for_status()
print(r.json().get("base64"))
PY
```

- [ ] 🧑 Colar o texto `data:image/png;base64,…` na barra do navegador e ler o QR no celular (*Aparelhos conectados*). O QR expira rápido; repetir se preciso. Limpar o terminal depois.
- [ ] 🧑 Conferir: mesma chamada em `/instance/connectionState/{nome}` deve dar `open`.
- Não publicar a Evolution na internet para parear. Alternativa: túnel SSH temporário até o `/manager`.

### 2.10. Ligar o beta
- [ ] 🧑 Depois do smoke (seção 6): `FECHAMENTO_ATIVO=true`, `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` e `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS`; redeploy.
- [ ] 🧑 Termo de uso, aviso de privacidade e 18+ entregues aos convidados antes do cadastro.

## 3. Variáveis

"Sim" = sem ela a stack não sobe.

| Nome | Obrigatória | Onde obter / padrão |
|---|---|---|
| `IMAGE_TAG` | Sim (após o novo compose) | `main`; um SHA só no rollback |
| `DATABASE_URL` | Sim | Supabase → *Connect* (seção 4) |
| `AUTHENTICATION_API_KEY` | Sim | gerar; o compose a repassa como `EVOLUTION_API_KEY` |
| `EVOLUTION_DB_PASSWORD` | Sim | gerar; só letras e números |
| `WEBHOOK_APIKEY` | Sim | gerar |
| `CHAVE_MESTRA` | Sim | gerar; exigida na subida, ainda sem uso no código |
| `OPENROUTER_API_KEY` | Para o beta | painel do OpenRouter; sem ela não extrai tarefas |
| `ADMIN_API_TOKEN` | Opcional | segredo longo; liga a API `/admin/ia/*` (ver `admin-ia.md`); sem ele as rotas não existem |
| `GROQ_API_KEY` | Para áudio | console do Groq |
| `FECHAMENTO_ATIVO` | Não | `false`; `true` no beta |
| `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` | Para o beta | 1 a 120; sem ela, atrasado não é enviado |
| `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS` | Para o beta | 31 ou mais |
| `NUMERO_OPERADOR` | Não | número do dono |
| `NUMERO_TEHIA` | Com cutucada/links `wa.me` | número da Tehia (DDI+DDD) |
| `URL_PUBLICA` | Com guildas | `https://<dominio-publico>` |
| `GUILDAS_ATIVAS` / `GUILDAS_BLOQUEIO_DIA8` | Não | `false` / `true` |
| `CARDS_ATIVOS` / `CUTUCADA_ATIVA` | Não | `false` |
| `BATERIA_ATIVA` / `BATERIA_ENCERRAMENTO` | Não | `false` / data `AAAA-MM-DD` (obrigatória se ativa) |
| `ENQUETE_ATIVA` / `ROTEAMENTO_IA_ATIVO` / `ECO_ATIVO` / `DEMO_ATIVA` | Não | manter `false` |
| `ECO_DESTINO_TESTE` | Não | não definir em produção |
| `CAPTURA_IA_LIMITE_DIARIO` | Não | 20 |
| `ESPACAMENTO_ENVIOS_SEGUNDOS` | Não | 2 (o compose repassa só ao `worker`) |
| `EVOLUTION_URL` / `EVOLUTION_INSTANCE` / `EVOLUTION_AUDIO_MAX_BYTES` | Não | não definir (padrões: serviço interno, `tehia`, 16 MiB) |
| `HEARTBEAT_URL` | Não | sem efeito hoje |
| `WEB_ATIVA` / `DESAFIOS_ATIVOS` | Não | `false`; ver [Bora junto](bora-junto.md) |
| `WEB_URL_BASE` / `SMTP_HOST` / `EMAIL_REMETENTE` | Com `WEB_ATIVA` | sem eles `api` e `worker` não sobem |
| `WEB_CABECALHO_IP` | Obrigatória para publicar a web | cabeçalho que o proxy da frente sobrescreve; vazio = sem limite por IP |
| `SMTP_PORTA` / `SMTP_USUARIO` / `SMTP_SENHA` / `SMTP_TLS` | Conforme o provedor | 587 com STARTTLS |
| `WEB_SEGREDO` | Não cadastrar | o Coolify gera (`SERVICE_PASSWORD_64_WEB`) |

Secrets do GitHub (environment `production`): `COOLIFY_WEBHOOK` e `COOLIFY_TOKEN`, obtidos no Coolify.

## 4. Supabase

**Conexão:** pooler em **modo sessão** (porta 5432 do pooler), salvo se a rede dos contêineres tiver IPv6, quando a direta serve (a direta é só IPv6 sem o add-on de IPv4).

```
postgresql+psycopg://postgres.<ref>:<senha>@<host-do-pooler>:5432/postgres?sslmode=require
```

- O prefixo `postgresql+psycopg://` é obrigatório: trocar o `postgresql://` que o painel mostra.
- `?sslmode=require` no final. Senha com símbolo precisa de codificação na URL.
- Na conexão direta o usuário é `postgres` e o host é o do projeto.
- **Nunca o modo transação (6543):** a fila usa `LISTEN/NOTIFY` e o driver usa prepared statements.
- **Limite de conexões:** API e worker abrem vários pools. Se aparecer `max clients reached`, subir o *Pool size* do pooler (ou usar a direta) [conferir o limite do plano].

**Banco limpo:** base existente, limpa uma única vez antes do primeiro deploy. Não importar nada do dev.

Antes de apagar:
1. Confirmar pelo painel que é a base certa e que nada mais a usa.
2. Listar o que há nela (schemas, tabelas, usuários de Auth, arquivos de Storage).
3. Recomendado: `pg_dump` guardado fora do repo.
4. Aceite explícito do dono.

Limpeza do schema da aplicação, no *SQL Editor* [ensaiar antes em banco local descartável]:

```sql
drop schema public cascade;
create schema public;
```

Isso remove tabelas, funções, tipos e extensões instaladas em `public`, além das permissões antigas do schema. Não apaga Auth, Storage nem outros schemas: se houver sobra neles, o dono decide caso a caso.

**Migrações:** o `migrar` roda `alembic upgrade heads` a cada deploy, antes de `api` e `worker`. Há **dois heads** por desenho (aplicação e Procrastinate). Criam também a turma 1 (150 vagas, 30 cadastros/dia, início fixo na `0013_turmas`). Não rodar `downgrade`.

**Segurança:** as tabelas ficam no schema `public` sem RLS. Com a Data API ligada, a chave pública do projeto daria acesso a elas. Desligar a Data API e conferir o *Security Advisor*.

**Backup:** adiado por decisão do dono. Sugestão mínima: um `pg_dump` manual antes de cada deploy com migração, guardado fora do repo. Conferir o que o plano do Supabase inclui.

## 5. nginx: o que expor

| Rota | Público? | Por quê |
|---|---|---|
| `/webhook/evolution` | **Não** | a Evolution chama `http://api:8000` pela rede interna |
| Evolution (`/manager`, API), Redis, Postgres da Evolution | **Não** | uso interno |
| `/docs`, `/redoc`, `/openapi.json` | **Não** | revelam a API |
| `/g/{token}` | Só com `GUILDAS_ATIVAS=true` | página do ranking |
| `/health` | Opcional | monitor externo |
| `/muse/`, `/.well-known/oauth-authorization-server/muse`, `/.well-known/oauth-protected-resource/muse/mcp` | Só com `MUSE_ATIVO=true` | [conector do Muse](../conector-muse.md) |

Não há painel nem rota de admin na API. O `portal` tem domínio e `server` próprios, só ao publicar o [Bora junto](bora-junto.md) (exige revisão jurídica do termo e ok do Joel); no domínio da API, `/api/` continua bloqueado. O WhatsApp não precisa de nenhuma porta de entrada.

Modelo (liberar só o necessário):

```nginx
server {
    listen 443 ssl;
    server_name <dominio-publico>;
    ssl_certificate     <caminho-do-certificado>;
    ssl_certificate_key <caminho-da-chave>;

    location = /health { proxy_pass http://<proxy-do-coolify>; include proxy_params; }
    location ^~ /g/    { proxy_pass http://<proxy-do-coolify>; include proxy_params; access_log off; }
    # Conector do Muse: só depois de decidir ligar. access_log off porque a consulta leva credenciais.
    location ^~ /muse/ { proxy_pass http://<proxy-do-coolify>; include proxy_params; access_log off; }
    location = /.well-known/oauth-authorization-server/muse       { proxy_pass http://<proxy-do-coolify>; include proxy_params; }
    location = /.well-known/oauth-protected-resource/muse/mcp     { proxy_pass http://<proxy-do-coolify>; include proxy_params; }
    location /         { return 404; }
}
```

`proxy_params` precisa preservar o `Host` (o proxy do Coolify roteia por ele). `access_log off` evita gravar o token. O proxy do Coolify não deve ser alcançável direto pela internet, senão o bloqueio do nginx é contornado.

## 6. Verificação e rollback

### Pós-deploy
- [ ] `deploy.yml` verde; job `deploy` com HTTP 2xx.
- [ ] Coolify: `api`, `worker`, `evolution`, `evolution-db`, `redis` saudáveis; `migrar` e `evolution-webhook` com código 0.
- [ ] De fora: `https://<dominio-publico>/health` → `{"status":"ok"}`.
- [ ] De fora: `/webhook/evolution`, `/docs` e `/openapi.json` → 404.
- [ ] Terminal da `api`: `alembic current` mostra os dois heads.
- [ ] Terminal do `worker`: `procrastinate --app=tehia.apps.worker.app.app healthchecks` sem erro.
- [ ] Evolution `open`; mensagem de um telefone de teste → cadastro, anotação, lembrete, "Fiz".
- [ ] Áudio de teste transcrito.
- [ ] Redeploy sem pedir QR de novo (volume persistiu).
- [ ] Logs sem segredo, telefone ou conteúdo de mensagem.
- [ ] O token do convite não passa pelo caminho da `api` (só no corpo do pedido); o log de acesso do portal fica desligado na borda (ver [Bora junto](bora-junto.md), seção 5).

`/health` não testa banco: só os itens do worker e da mensagem provam que ele está ligado.

### Rollback
1. Coolify: `IMAGE_TAG=<sha-anterior-verde>` → *Redeploy*.
2. Migrações **não** são desfeitas. Se a versão antiga não rodar com o schema novo, corrigir para a frente.
3. O compose continua vindo da `main`: se o problema for nele, reverter o commit por PR.
4. Nunca apagar os volumes da Evolution.
5. Para calar o sistema: parar o `worker` (envios) ou a stack inteira.
6. Corrigido: voltar `IMAGE_TAG=main`.

No primeiro deploy não há versão anterior: falhou, parar a stack. Limpar o banco de novo só com novo aceite do dono.

## 7. Perguntas em aberto

1. O nginx fica exposto direto ou atrás de um túnel/Cloudflare? Como fica o endereço do webhook de deploy do Coolify (o mesmo arranjo da referência)?
2. Qual base Supabase existente será usada? Algo mais depende dela? Há dado a guardar antes de limpar?
3. Qual número dedicado será pareado em produção?
4. Plano do Supabase (gratuito ou pago)? Há IPv6 no servidor?
5. Precisa de algo público já no beta (landing)? Sem guildas, só `/health`, e a entrada no nginx pode esperar.
6. A turma 1 tem início fixo na migração: serve para o beta ou precisa mudar antes do primeiro deploy?
7. Backup continua adiado? (O monitor externo não está adiado: é requisito do go-live e ainda não existe.)
8. A limpeza de 30 dias da Evolution precisa existir antes dos convidados?
9. Sem staging, o deploy sai a cada merge na `main`. Quer aprovação manual no environment `production`? (A regra de aprovação da referência não foi conferida.)
