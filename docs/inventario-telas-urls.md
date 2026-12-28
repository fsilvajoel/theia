# Inventário de telas, rotas e URLs

Conferido no código (`src/tehia/apps/api`, `portal/src/app`). Variáveis aparecem só pelo nome.

## 1. API (`src/tehia/apps/api`, porta interna 8000)

| Método | Rota | Quando existe | O que faz |
|---|---|---|---|
| GET | `/health` | sempre | `{"status":"ok"}`; não testa o banco |
| POST | `/webhook/evolution` | sempre | Entrada do WhatsApp; exige `X-API-Key` |
| GET | `/g/{token}` | sempre (404 sem `GUILDAS_ATIVAS`) | Página de ranking da guilda, só leitura |
| GET | `/docs`, `/redoc`, `/openapi.json` | `DOCS_ATIVOS` | Só para desenvolvimento |
| GET, PUT, GET | `/admin/ia/cadeia`, `/admin/ia/cadeia`, `/admin/ia/estado` | `ADMIN_API_TOKEN` | Cadeia de modelos de IA ([guia](deploy/admin-ia.md)) |
| POST | `/pagamentos/aviso/mercadopago` | `MERCADO_PAGO_TOKEN` | Aviso de pagamento |
| GET | `/.well-known/oauth-authorization-server/muse` | `MUSE_ATIVO` | Metadados OAuth do conector |
| GET, POST | `/muse/autorizar`, `/muse/authorize` | `MUSE_ATIVO` | Autorização |
| POST | `/muse/token`, `/muse/register`, `/muse/revoke` | `MUSE_ATIVO` | Tokens |
| — | `/muse/mcp` | `MUSE_ATIVO` | Servidor MCP ([guia](conector-muse.md)) |

### API web (`/api`, exige `WEB_ATIVA`; usada só pelo portal)

| Grupo | Rotas | Flag extra |
|---|---|---|
| Acesso | `POST /api/entrar`, `/api/entrar/confirmar`, `/api/sair`, `/api/sair/todos` | — |
| Conta | `GET, PATCH, DELETE /api/eu`; `POST /api/cadastro` | — |
| Tarefas | `GET, POST /api/tarefas`; `POST /api/tarefas/{id}/concluir` e `/descartar`; `GET /api/progresso` | — |
| Desafios | `GET, POST /api/desafios`; `GET /api/desafios/{id}` e `/convite`; `POST .../convite/trocar`, `/proxima`, `/marcar`, `/desmarcar`, `/reacoes`, `/remover`, `/sair`, `/repetir`; `POST /api/convite/previa` e `/api/convite/entrar` | `DESAFIOS_ATIVOS` |
| Salas e avisos | `GET /api/desafios/{id}/sala`; `POST .../sala/entrar`; `POST /api/salas/{id}/sair` e `/resposta`; `GET, POST /api/avisos`; `POST /api/avisos/desligar` | `SALAS_ATIVAS` |
| Cartão | `GET /api/desafios/{id}/cartao` e `cartao.png`; `POST .../cartao/autorizar` | `RETROSPECTIVA_ATIVA` |
| WhatsApp | `GET /api/whatsapp`; `POST /api/whatsapp/codigo`, `/confirmar`, `/cancelar`, `/desligar` | `LIGAR_WHATSAPP_ATIVO` |
| Cobrança | `GET, POST /api/desafios/{id}/cobranca`; `POST .../cobranca/conferir` | `COBRANCA_ATIVA` |

## 2. Portal (`portal/`, porta 3000)

Instalável (PWA, ADR 0028), com entrada por link de e-mail (ADR 0029). Repassa `/api/*` para a API. Publicado em https://tehia.fsilvajoel.com.br.

| Rota | Tela |
|---|---|
| `/conheca`, `/termo` | Apresentação e termo |
| `/entrar`, `/entrar/confirmar`, `/cadastro` | Entrada e cadastro |
| `/`, `/jogo`, `/espaco`, `/conta` | Juntos, meu jogo, meu espaço e conta |
| `/desafios/novo`, `/desafios/[id]`, `/desafios/[id]/sala` | Desafios e sessão |
| `/convite/[token]` | Convite |
| `/avisos/desligar` | Desligar avisos por e-mail |
| `/manifest.webmanifest`, `/sw.js`, `offline.html` | Instalação e tela sem internet |

Mapa de estados das telas: [telas/app-bora-junto.md](telas/app-bora-junto.md).

## 3. Worker

Sem porta HTTP. Processa a fila Procrastinate (mensagens, lembretes, check-in, fechamento, cards, guildas, avisos de sala, cobranças, exclusão). Há a CLI de demonstração (`apps/worker/demo.py`, `DEMO_ATIVA`) e `tehia.cli`.

## 4. Evolution (WhatsApp não oficial)

Porta interna 8080, instância padrão `tehia`. O serviço `evolution-webhook` do Compose aponta o webhook para a API pela rede interna. O webhook não é público. Saídas: texto, imagem, enquete (`ENQUETE_ATIVA`) e download de áudio.

## 5. Canais e exposição

O motor fala com os canais por portas (`src/tehia/shared/portas/canal.py`). Um novo canal de mensagem implementa `CanalPort` num adaptador, cria a própria rota de webhook com verificação de origem e é escolhido na composição do worker. O que pode ser exposto publicamente está em [deploy/bora-junto.md](deploy/bora-junto.md) e no [checklist](deploy/checklist-coolify.md).

## 6. Observabilidade

Logs JSON só com campos permitidos (ADR 0021). Monitor externo planejado em [plano-monitoramento-logs.md](deploy/plano-monitoramento-logs.md); `HEARTBEAT_URL` ainda não é usada.
