# Inventário de telas, rotas e URLs

Estado do código em 27/12/2026. Sem segredos: variáveis aparecem só pelo nome.

## 1. API FastAPI (`src/tehia/apps/api`)

Porta interna 8000 (`uvicorn tehia.apps.api.main:app`). Em produção, `expose` apenas na rede interna do Compose; em dev, `8000:8000`.

| Método | Rota | Auth | O que faz |
|---|---|---|---|
| GET | `/health` | nenhuma | Devolve `{"status":"ok"}`. Usada no healthcheck do Compose. Filtrada do access log. |
| POST | `/webhook/evolution` | header `X-API-Key` = `WEBHOOK_APIKEY` (comparação em tempo constante; 401 se faltar ou errar) | Recebe eventos da Evolution. Normaliza, deduplica (`registrar`), enfileira `processar_mensagem` no Procrastinate com lock por conversa. Respostas: `{"recebido":true}` + `ignorado`, `duplicado` ou `enfileirado`; 400 JSON inválido; 503 falha ao enfileirar. |
| GET | `/g/{token}` | token na URL (regex `[A-Za-z0-9_-]{22,64}`) | Página HTML de ranking da guilda, só leitura. Token inválido ou desconhecido: 404 neutro. Cabeçalhos: `Cache-Control: no-store`, CSP `default-src 'none'`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`. **Só ativa com `GUILDAS_ATIVAS=true`**; sem a flag, sempre 404. |
| GET | `/docs`, `/redoc`, `/openapi.json` | nenhuma | Só existem com `DOCS_ATIVOS=true` (desligado por padrão; ligar só em dev). |

O webhook trata texto, áudio (baixado só no worker) e voto de enquete. Qualquer outro tipo é ignorado.

### Rotas administrativas (planejadas, **não existem no código**)
Change `openspec/changes/configuracao-operacional-admin`. Autenticação `Authorization: Bearer` com `ADMIN_API_TOKEN`; sem a variável, as rotas devem responder 404.

| Método | Rota | Finalidade |
|---|---|---|
| GET | `/admin/ia/cadeia` | Lista a cadeia ordenada de modelos de IA. |
| PUT | `/admin/ia/cadeia` | Atualiza a cadeia (1 a 5 IDs `provedor/modelo`, sem duplicata). |
| GET | `/admin/ia/estado` | Último modelo que respondeu e último erro por modelo. |
| GET | `/admin/whatsapp/ritmo` | Faixa de atraso de resposta (`min_ms`/`max_ms`), origem e `atualizado_em`. |
| PUT | `/admin/whatsapp/ritmo` | Grava a faixa (0 a 30000 ms, `min <= max`; 422 fora disso). |

## 2. Worker (sem rota HTTP)

`src/tehia/apps/worker`: processa a fila Procrastinate (mensagens, lembretes, check-in, fechamento, cards, turmas, guildas, exclusão). Não expõe porta. Há uma CLI de demonstração (`apps/worker/demo.py`, exige `DEMO_ATIVA=true`) e `tehia.cli` (`config set`).

## 3. Portal Next.js (`portal/`)

PWA (ADR 0028). Hoje tem **uma única tela**, sem login e sem chamada à API.

| Rota | Arquivo | Conteúdo |
|---|---|---|
| `/` | `portal/src/app/page.tsx` | Saudação da Tehia e `PainelLembretes`, com lembretes **falsos** do dia e as respostas Fiz / Adiar 15 min / Hoje não, só em memória do navegador. |
| `/manifest.webmanifest` | `portal/src/app/manifest.ts` | Manifesto PWA (nome, cores, ícones 192/512, `start_url: /`). |
| (ícone) | `portal/src/app/favicon.ico` | Favicon. |

O portal ainda não é publicado nem integrado ao backend.

## 4. Telas de referência (mockups)

`docs/telas/`: `02_checkin_manha.png` e `04_brain_dump.png` (ilustrações; fontes em `docs/telas/fonte/`). Não são rotas.

## 5. Evolution API (WhatsApp não oficial)

- Imagem `evoapicloud/evolution-api:v2.3.8`, porta interna 8080, instância padrão `tehia` (`EVOLUTION_INSTANCE`).
- A API conversa com a Evolution em `EVOLUTION_URL` (padrão `http://evolution:8080`) com `EVOLUTION_API_KEY`.
- Um serviço de configuração do Compose registra o webhook da Evolution para `http://api:8000/webhook/evolution`, na rede interna. **O webhook não é público.**
- Saídas usadas: texto, imagem (cards), enquete (`ENQUETE_ATIVA`, com resposta numerada como reserva) e download de áudio.

## 6. Observabilidade

- Logs JSON estruturados, só com campos permitidos (ADR 0021): sem conteúdo de mensagem nem dado pessoal.
- Grafana/Loki na VM 260 (docker), porta 3300. Painéis planejados em `docs/deploy/grafana/` (change `configuracao-operacional-admin`). Ver ADR 0013 e `docs/deploy/plano-monitoramento-logs.md`.
- `HEARTBEAT_URL`: monitor externo opcional do worker.

## 7. Exposição pública

Conforme `docs/deploy_homeserver_coolify.md`: o WhatsApp roda em rede interna, sem webhook público. Cloudflare Tunnel só para landing, admin e a página `/g/{token}` (`URL_PUBLICA` monta os links enviados aos usuários). Deploy pelo Coolify a cada push na `main`; imagem `ghcr.io/fsilvajoel/theia-api`.

## 8. Flags que ligam ou desligam interfaces

`GUILDAS_ATIVAS` (`/g/{token}` e comandos de guilda), `GUILDAS_BLOQUEIO_DIA8`, `CARDS_ATIVOS`, `CUTUCADA_ATIVA`, `BATERIA_ATIVA` (+ `BATERIA_ENCERRAMENTO`), `FECHAMENTO_ATIVO`, `ENQUETE_ATIVA`, `ROTEAMENTO_IA_ATIVO`, `ECO_ATIVO`, `DEMO_ATIVA`, `DOCS_ATIVOS`.

## 9. Como conectar outras interfaces ao motor

### O que existe hoje
O motor é agnóstico ao canal por uma porta, `CanalPort` (`src/tehia/shared/portas/canal.py`):

- `enviar_texto(destino, texto)`
- `enviar_imagem(destino, imagem, legenda)`
- `perguntar(destino, pergunta_id, texto, opcoes)` (pergunta com opções: enquete no não oficial; botão no oficial)
- `normalizar(payload)` → `MensagemRecebida | RespostaOpcao | Ignorada`

Contratos de dados: `MensagemRecebida(canal, id_externo, remetente, tipo, texto, encaminhada, recebida_em)`, onde `tipo` é `texto`, `audio` ou voto. Fluxo de entrada: webhook → `normalizar` → registro idempotente por `id_externo` → fila (lock por `canal`+`remetente`) → worker → `Entrada` (mensagem, resposta de opção ou evento proativo) → máquina de conversa → ações (`EnviarTexto`, `Perguntar`, `EnviarImagem` etc.) → `CanalPort`.

O **único adaptador** é o da Evolution (`src/tehia/adaptadores/evolution`). Não existe API pública para terceiros: o único ponto de entrada HTTP é `POST /webhook/evolution`, com chave fixa e formato de payload da Evolution.

### Para adicionar um canal (ex.: Meta Cloud API oficial)
1. Implementar `CanalPort` num novo adaptador em `src/tehia/adaptadores/<canal>/` (envio, enquete/botão, normalizador do payload).
2. Criar uma rota de webhook própria (ex.: `/webhook/<canal>`), com verificação de assinatura do provedor, reutilizando registro idempotente e `enfileirar`.
3. Escolher o adaptador na composição do worker (`apps/worker/composicao.py`); hoje a escolha é fixa na Evolution.
4. Respeitar `MensagemRecebida.canal` para o lock e a deduplicação não colidirem entre canais.

### O que faltaria para uma API pública
- **Autenticação por cliente** (chaves ou OAuth por integrador), hoje só existe uma chave compartilhada do webhook.
- **Contrato versionado** (ex.: `/v1/mensagens`, `/v1/eventos`) e esquema OpenAPI publicado; `/docs` está desligado por padrão.
- **Entrega de respostas ao cliente**: hoje o motor responde pelo `CanalPort`; um canal "API" precisaria de um adaptador que devolva por callback/webhook de saída ou por consulta (polling).
- **Identidade do usuário por canal**: o remetente é o telefone do WhatsApp; outros canais precisam de um identificador e de vínculo à mesma pessoa.
- **Limites e abuso**: taxa por cliente, tamanho de payload, auditoria.
- **Exposição**: hoje não há webhook público; seria preciso rota pública via Cloudflare Tunnel, com WAF e rate limit.
- **Portal e admin**: o portal não consome API alguma; as rotas `/admin/*` estão só planejadas. Caminho natural: a API administrativa da change `configuracao-operacional-admin` e o portal consumindo-a depois.
