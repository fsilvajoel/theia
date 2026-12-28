# Guia de deploy e operação (Coolify)

Repo público: nada de IP, host, URL de painel, token ou telefone aqui. Os `<marcadores>` são preenchidos só no Coolify, no GitHub ou no nginx.

Ambientes: **produção** (Coolify + Supabase) e **dev** (máquina local, `docker-compose.yml` + `compose.dev.yml`). Sem staging.

**Situação:** produção no ar; o deploy roda sozinho a cada push na `main`. Visão geral, plano de contingência e backup: [deploy_homeserver_coolify.md](../deploy_homeserver_coolify.md).

**Quem:** 🧑 só o dono · 🤖 agente pode fazer (no repo, com PR; merge só com ok). Agente não mexe em produção sem ok.

## 1. Como o deploy funciona

1. PR e push na `main` → workflow `verificar` (lint, formato, tipos, fronteiras, testes).
2. `verificar` verde num push na `main` → workflow `deploy` (também dá para disparar à mão). O job `imagem` publica `ghcr.io/fsilvajoel/theia-api` e `theia-portal` com as tags `main` e SHA do commit. Se só o portal falhar, a API é publicada mesmo assim.
3. O job `deploy` chama o webhook do Coolify com os secrets do repositório `COOLIFY_WEBHOOK` e `COOLIFY_TOKEN` (só o token, sem `Bearer`). Sem eles, o job falha.
4. O Coolify usa `docker-compose.prod.yml`, com *Auto Deploy* desligado: só baixa as imagens e sobe.

| Serviço | Papel |
|---|---|
| `migrar` | `alembic upgrade heads`; roda uma vez antes de `api` e `worker` |
| `api` | FastAPI; porta 8000 só na rede interna (o proxy do Coolify roteia pelo domínio) |
| `worker` | Procrastinate; healthcheck lê o heartbeat dele no banco |
| `evolution`, `evolution-db`, `redis` | WhatsApp; a sessão fica nos volumes `evolution_instances` e `evolution_db` |
| `evolution-webhook` | cria a instância e aponta o webhook; roda uma vez |
| `portal` | só com `COMPOSE_PROFILES=portal` (ver [Bora junto](bora-junto.md)) |

O banco da aplicação fica no Supabase, fora do Compose.

O que ainda falta no repositório: envio do heartbeat externo (`HEARTBEAT_URL` é lida, mas nada a chama), usuário não root no `Dockerfile` da API e validação do Compose no CI. Cards em `openspec/changes/`.

## 2. Montar do zero

Para recriar o ambiente. Em um ambiente que já está no ar, não repetir.

### 2.1. Chaves

- [ ] 🧑 Segredos internos (Evolution, webhook, chave mestra, banco da Evolution, Muse, web): **não gerar**; o Coolify cria as variáveis `SERVICE_PASSWORD_*` e as guarda.
- [ ] 🧑 Chaves de produção no OpenRouter (com limite de gasto e política sem retenção de dados) e no Groq (Zero Data Retention), diferentes das de dev.

### 2.2. Supabase

- [ ] 🧑 Preparar a base (seção 4) e montar a `DATABASE_URL`.

### 2.3. GitHub e imagem

- [ ] 🧑 Rodar `deploy` à mão para publicar a imagem.
- [ ] 🧑 No pacote do GHCR: visibilidade **Public**, ou `docker login ghcr.io` no servidor do Coolify com token `read:packages`.

### 2.4. Coolify

- [ ] 🧑 Recurso *Public Repository*, build pack **Docker Compose**, branch `main`, arquivo `/docker-compose.prod.yml`.
- [ ] 🧑 Variáveis da seção 3. Segredos marcados como tal. Variável vazia é ignorada pela aplicação.
- [ ] 🧑 Domínio do serviço `api`: `http://<dominio-publico>:8000` (`http` porque o TLS termina no nginx). `evolution`, `redis`, `evolution-db` e `worker` sem domínio.
- [ ] 🧑 Desligar *Auto Deploy*; conferir os volumes `evolution_instances` e `evolution_db`.
- [ ] 🧑 `migrar` e `evolution-webhook` saem com código 0. Se o Coolify marcar a stack como não saudável, excluí-los do healthcheck dele.
- [ ] 🧑 Criar token de API (permissão de deploy), copiar a URL de deploy do recurso e cadastrar `COOLIFY_WEBHOOK` e `COOLIFY_TOKEN` nos secrets do repositório.

### 2.5. DNS, TLS e nginx

- [ ] 🧑 DNS de `<dominio-publico>`, certificado e entrada no nginx (seção 5).

### 2.6. Parear o WhatsApp

- [ ] 🧑 Número dedicado. Ele **não** pode estar pareado também no dev: os dois ambientes responderiam.
- [ ] 🧑 No *Terminal* do contêiner `api`:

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
- [ ] 🧑 A mesma chamada em `/instance/connectionState/{nome}` deve dar `open`.
- Não publicar a Evolution na internet para parear. Alternativa: túnel SSH temporário até o `/manager`.

### 2.7. Antes de convidar

- [ ] 🧑 Termo de uso, aviso de privacidade e 18+ entregues aos convidados antes do cadastro.

## 3. Variáveis

A lista completa repassada aos contêineres está em `docker-compose.prod.yml`; os padrões, em `src/tehia/settings.py`.

| Nome | Obrigatória | Onde obter / padrão |
|---|---|---|
| `DATABASE_URL` | Sim | Supabase (seção 4) |
| `BANCO_POOL_TAMANHO` e `BANCO_POOL_EXCEDENTE` | Não | 2 e 1, por processo (API e worker) |
| `OPENROUTER_API_KEY` | Para extrair tarefas | painel do OpenRouter |
| `GROQ_API_KEY` | Para áudio | console do Groq |
| `IMAGE_TAG` | Não | `main`; um SHA só no rollback |
| `FECHAMENTO_ATIVO` | Não | `false` |
| `EVOLUTION_LIMPEZA_ATIVA` | Para limpar as cópias | `false`; liga a limpeza da Evolution (`api` e `worker`), ver seção 4.2 |
| `EVOLUTION_RETENCAO_DIAS` | Com a limpeza | 1 a 365 (decidido: 30); vazio ou inválido não apaga por idade (só o `worker`) |
| `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` | Recomendada | 1 a 120; sem ela, lembrete atrasado mais de 5 min não é enviado |
| `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS` | Não | 31 ou mais |
| `NUMERO_OPERADOR` | Não | número do dono |
| `NUMERO_TEHIA` | Com cutucada ou links `wa.me` | número da Tehia (DDI+DDD) |
| `URL_PUBLICA` | Com guildas | `https://<dominio-publico>` |
| `GUILDAS_ATIVAS` / `GUILDAS_BLOQUEIO_DIA8` | Não | `false` / `true` |
| `CARDS_ATIVOS` / `CUTUCADA_ATIVA` | Não | `false` |
| `BATERIA_ATIVA` / `BATERIA_ENCERRAMENTO` | Não | `false` / data `AAAA-MM-DD` (obrigatória se ativa) |
| `ENQUETE_ATIVA` / `ROTEAMENTO_IA_ATIVO` / `ECO_ATIVO` / `DEMO_ATIVA` | Não | manter `false` |
| `CONVERSA_IA_ATIVA` / `CONVERSA_IA_NUMEROS` / `CONVERSA_IA_LIMITE_DIARIO` | Não | `false`; ao ligar, informar os números liberados (começar pelo do dono). Sem número na lista, ninguém usa. Limite padrão: 60 por dia |
| `ECO_DESTINO_TESTE` | Não | não definir em produção |
| `CAPTURA_IA_LIMITE_DIARIO` | Não | 20 |
| `ESPACAMENTO_ENVIOS_SEGUNDOS` | Não | 2 (só o `worker`) |
| `ATRASO_DIGITACAO_MIN_SEGUNDOS` / `ATRASO_DIGITACAO_MAX_SEGUNDOS` | Não | 1 e 2 (só o `worker`); "digitando..." antes de cada envio |
| `EVOLUTION_URL` / `EVOLUTION_INSTANCE` / `EVOLUTION_AUDIO_MAX_BYTES` | Não | não definir (serviço interno, `tehia`, 16 MiB) |
| `FORWARDED_ALLOW_IPS` | Não | redes privadas; nunca `*` |
| `ADMIN_API_TOKEN` | Não | liga `/admin/ia/*` (ver [admin-ia.md](admin-ia.md)) |
| `HEARTBEAT_URL` / `MONITOR_WHATSAPP_URL` / `MONITOR_LEMBRETES_URL` / `MONITOR_IA_URL` | Recomendadas | checks do [vigia externo](monitor-externo.md); só o `worker` usa; são segredo |
| `MUSE_*` | Só com o conector | ver [conector do Muse](../conector-muse.md) |
| `LOGIN_CONTAS_TESTE` | Não | vazia; contas de teste `email:senha` separadas por vírgula ([roteiro](teste-com-varias-pessoas.md)) |
| `WEB_*`, `SMTP_*`, `EMAIL_REMETENTE`, `DESAFIOS_ATIVOS`, `SALAS_ATIVAS`, `LIGAR_WHATSAPP_ATIVO`, `RETROSPECTIVA_*`, `COBRANCA_ATIVA`, `MERCADO_PAGO_*` | Não | desligadas; ver [Bora junto](bora-junto.md) |

`EVOLUTION_DB_URL` não se cadastra: o Compose monta a partir da senha do banco da Evolution.

Gerados pelo Coolify, não cadastrar: `SERVICE_PASSWORD_64_EVOAPI`, `SERVICE_PASSWORD_64_WEBHOOK`, `SERVICE_PASSWORD_64_MESTRA`, `SERVICE_PASSWORD_EVODB`, `SERVICE_PASSWORD_64_MUSE`, `SERVICE_PASSWORD_64_WEB`.

## 4. Supabase

**Conexão:** pooler em **modo sessão** (porta 5432 do pooler), salvo se a rede dos contêineres tiver IPv6, quando a direta serve (a direta é só IPv6 sem o add-on de IPv4).

```
postgresql+psycopg://postgres.<ref>:<senha>@<host-do-pooler>:5432/postgres?sslmode=require
```

- O prefixo `postgresql+psycopg://` é obrigatório: trocar o `postgresql://` que o painel mostra.
- `?sslmode=require` no final. Senha com símbolo precisa de codificação na URL.
- Na conexão direta o usuário é `postgres` e o host é o do projeto.
- **Nunca o modo transação (6543):** a fila usa `LISTEN/NOTIFY` e o driver usa prepared statements.
- API e worker abrem vários pools. Se aparecer `max clients reached`, subir o *Pool size* do pooler.

**Base nova ou reaproveitada:** não importar nada do dev. Limpar uma base existente apaga tudo, sem volta: só com aceite explícito do dono, depois de conferir que é a base certa, listar o conteúdo e guardar um `pg_dump` fora do repo. Nenhum agente executa sem esse aceite. Limpeza do schema da aplicação (ensaiar antes em banco descartável):

```sql
drop schema public cascade;
create schema public;
```

Não apaga Auth, Storage nem outros schemas.

**Migrações:** o `migrar` roda a cada deploy. Há **dois heads** por desenho (aplicação e Procrastinate). Não rodar `downgrade` sem cópia do banco e ok do dono.

**Segurança:** ver seção 4.1. Manter a Data API desligada e conferir o *Security Advisor*.

**Backup:** adiado por decisão do dono. Mínimo sugerido: `pg_dump` manual antes de deploy com migração, guardado fora do repo.

### 4.1. RLS

A migração `0036_rls` liga RLS, sem políticas e sem `FORCE`, em todas as tabelas do schema `public` (inclusive as da fila e a `alembic_version`) e põe a view em `security_invoker`. Aplicação, worker e Alembic usam o dono das tabelas, que não é afetado; outro papel não lê linha alguma.

- [ ] 🧑 Antes do merge: conferir, no SQL Editor, que o dono das tabelas é o usuário da `DATABASE_URL` (`select tableowner, count(*) from pg_tables where schemaname='public' group by 1;`). Se houver outro dono, não publicar. Postgres 15 ou mais.
- [ ] 🧑 Depois do deploy: `/health`, mensagem de teste e `alembic current` com `0036_rls`.
- O `migrar` roda com a versão antiga ainda no ar; se não conseguir a trava em 30 s ele falha sem aplicar nada. Nesse caso, parar o `worker` e repetir o deploy.
- Tabela nova precisa de `ENABLE ROW LEVEL SECURITY` na própria migração (o teste `test_rls.py` cobra).
- Reverter: rodar o SQL abaixo como dono, ou `alembic downgrade` para a revisão anterior (desfaz também a tabela de pendências). Voltar só a imagem não desfaz o RLS e o `migrar` antigo falha por não conhecer a revisão.

```sql
do $$ declare t record; begin
  for t in select tablename from pg_tables where schemaname = 'public' and tableowner = current_user loop
    execute format('alter table public.%I disable row level security', t.tablename);
  end loop;
end $$;
```

### 4.2. Limpeza das cópias na Evolution

Desligada por padrão. Ligada, o `worker` apaga de hora em hora as mensagens com mais de `EVOLUTION_RETENCAO_DIAS` dias e, a cada 5 minutos, as de quem confirmou o APAGAR (inclusive pela web). O apagamento **não tem volta**.

- [ ] 🧑 Manter a imagem da Evolution fixada na versão atual: a limpeza escreve direto nas tabelas dela.
- [ ] 🧑 Definir `EVOLUTION_RETENCAO_DIAS=30` e `EVOLUTION_LIMPEZA_ATIVA=true`; redeploy.
- [ ] 🧑 Na hora seguinte, o log do `worker` mostra `channel_copies.expired` com a contagem, sem `channel_copies.not_configured` nem `..._failed`.
- Parar: `EVOLUTION_LIMPEZA_ATIVA=false` e redeploy. Pedidos já registrados ficam em `apagamentos_canal` até religar.
- Quem usou APAGAR com a limpeza desligada não gera pedido: a cópia sai pelo prazo.
- Não alcança: a conversa no aparelho da pessoa e no da Tehia, o cache do Redis, os logs da Evolution e backups dos volumes.

## 5. nginx: o que expor

Desenho decidido; a configuração real do servidor não está no repositório.

| Rota | Público? | Por quê |
|---|---|---|
| `/webhook/evolution` | **Não** | a Evolution chama `http://api:8000` pela rede interna |
| Evolution, Redis, Postgres da Evolution | **Não** | uso interno |
| `/admin/*` | **Não** | API administrativa |
| `/docs`, `/redoc`, `/openapi.json` | **Não** | desligados por padrão (`DOCS_ATIVOS`) |
| `/g/{token}` | Só com `GUILDAS_ATIVAS=true` | página do ranking |
| `/health` | Opcional | monitor externo |
| `/muse/`, `/.well-known/oauth-authorization-server/muse`, `/.well-known/oauth-protected-resource/muse/mcp` | Só com `MUSE_ATIVO=true` | [conector do Muse](../conector-muse.md) |
| `/pagamentos/aviso/mercadopago` | Só com a cobrança | [Bora junto](bora-junto.md), seção 11 |

O `portal` tem domínio e `server` próprios ([Bora junto](bora-junto.md), seção 2); no domínio da API, `/api/` continua bloqueado. O WhatsApp não precisa de porta de entrada.

Modelo (liberar só o necessário):

```nginx
server {
    listen 443 ssl;
    server_name <dominio-publico>;
    ssl_certificate     <caminho-do-certificado>;
    ssl_certificate_key <caminho-da-chave>;

    location = /health { proxy_pass http://<proxy-do-coolify>; include proxy_params; }
    location ^~ /g/    { proxy_pass http://<proxy-do-coolify>; include proxy_params; access_log off; }
    # Conector do Muse: só se ligado. access_log off porque a consulta leva credenciais.
    location ^~ /muse/ { proxy_pass http://<proxy-do-coolify>; include proxy_params; access_log off; }
    location = /.well-known/oauth-authorization-server/muse       { proxy_pass http://<proxy-do-coolify>; include proxy_params; }
    location = /.well-known/oauth-protected-resource/muse/mcp     { proxy_pass http://<proxy-do-coolify>; include proxy_params; }
    # Aviso do pagamento: só com a cobrança.
    location = /pagamentos/aviso/mercadopago { proxy_pass http://<proxy-do-coolify>; include proxy_params; }
    location /         { return 404; }
}
```

`proxy_params` precisa preservar o `Host` (o proxy do Coolify roteia por ele). O proxy do Coolify não deve ser alcançável direto pela internet, senão o bloqueio do nginx é contornado.

## 6. Verificação e rollback

### Pós-deploy

- [ ] Workflow `deploy` verde; job `deploy` com HTTP 2xx.
- [ ] Coolify: `api`, `worker`, `evolution`, `evolution-db`, `redis` saudáveis; `migrar` e `evolution-webhook` com código 0.
- [ ] De fora: `https://<dominio-publico>/health` → `{"status":"ok"}`.
- [ ] De fora: `/webhook/evolution`, `/docs` e `/openapi.json` → 404.
- [ ] Terminal da `api`: `alembic current` mostra os dois heads.
- [ ] Evolution `open`; mensagem de um telefone de teste → anotação, lembrete, "Fiz".
- [ ] Áudio de teste transcrito.
- [ ] Redeploy sem pedir QR de novo (volume persistiu).
- [ ] Logs sem segredo, telefone ou conteúdo de mensagem.

`/health` não testa banco: só o worker saudável e a mensagem de teste provam que o bot responde.

### Rollback

1. Coolify: `IMAGE_TAG=<sha-anterior-verde>` → *Redeploy*.
2. Migrações **não** são desfeitas, e uma imagem anterior a uma migração já aplicada não a conhece: o `migrar` falha e a `api` não sobe. Nesse caso, corrigir para a frente (ou ver [Bora junto](bora-junto.md), seção 9).
3. O Compose continua vindo da `main`: se o problema for nele, reverter o commit por PR.
4. Nunca apagar os volumes da Evolution.
5. Para calar o sistema: parar o `worker` (envios) ou a stack inteira.
6. Corrigido: voltar `IMAGE_TAG=main`.

## 7. Perguntas em aberto

1. Backup continua adiado?
2. O monitor externo era requisito do go-live e ainda não existe: quando entra? (ver [plano de monitoramento](plano-monitoramento-logs.md))
3. Ativar a limpeza de 30 dias da Evolution (seção 4.2) antes de mais convidados?
4. Sem staging, o deploy sai a cada merge na `main`. Quer aprovação manual antes do job `deploy`?
