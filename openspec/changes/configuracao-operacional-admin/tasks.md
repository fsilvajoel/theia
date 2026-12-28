# Tasks (cadeia de modelos de IA e ritmo de resposta do WhatsApp)

> **Só começar depois do merge do lote `obs-logs`** (change `logs-json-seguros`, branches `router/obs-*`): ele toca `src/tehia/adaptadores/openrouter/ia.py`, `src/tehia/adaptadores/evolution/cliente.py` e `src/tehia/apps/worker/processador.py`, e adiciona `latencia_ms`. Reaproveitar os logs de lá; não duplicar.

## 1. Porta e leitura da configuração

- [x] 1.1 Implementar `ConfiguracaoTabela.get/set` com cache de TTL configurável (padrão 45 s) sobre a tabela `configuracao_operacional`, mantendo a queda para o ambiente. Arquivos: `src/tehia/adaptadores/configuracao/adaptador.py`, `src/tehia/shared/portas/configuracao.py`. Teste: `uv run pytest tests/unit/configuracao -q`
- [x] 1.2 Função pura `ler_cadeia(config) -> list[str]` com validação e queda para `CADEIA_PADRAO` + aviso `cadeia_invalida`. Arquivos: novo `src/tehia/adaptadores/openrouter/cadeia.py`. Teste: `uv run pytest tests/unit/openrouter/test_cadeia.py -q` (vazio, JSON quebrado, ID inválido, >5, duplicata, valor válido, banco fora)

## 2. Cadeia com fallback

- [x] 2.1 Trocar `modelo_principal/modelo_reserva` por provedor de cadeia; percorrer a lista; elegíveis 402/404/429/5xx/timeout/transporte; `resposta_invalida`, 401 e 403 não avançam. Arquivos: `src/tehia/adaptadores/openrouter/ia.py`. Teste: `uv run pytest tests/unit/openrouter -q` (cenários 402, 404, esgotada, inválida, 401)
- [x] 2.2 Garantir `provider` ZDR em todos os passos e ausência de chave/texto nos logs. Arquivos: mesmo, mais teste de captura de log. Teste: `uv run pytest tests/unit/openrouter -q -k "zdr or log"`
- [x] 2.3 Ligar a cadeia em `apps/worker/composicao.py` (~linha 505) e na API. Teste: `uv run pytest tests/unit/worker -q -k composicao`
- [x] 2.4 Registrar último sucesso/erro por modelo (`ia_estado_modelo`), com limite de uma escrita a cada 30 s por modelo e processo. Arquivos: novo `src/tehia/adaptadores/openrouter/estado.py`. Teste: `uv run pytest tests/unit/openrouter/test_estado.py -q`

## 3. API administrativa

- [x] 3.1 `ADMIN_API_TOKEN` em `src/tehia/settings.py` (`SecretStr | None`); dependência de autenticação com `hmac.compare_digest`; rotas só montadas se o token existir. Arquivos: `src/tehia/settings.py`, novo `src/tehia/apps/api/rotas/admin_ia.py`, `src/tehia/apps/api/main.py`. Teste: `uv run pytest tests/unit/api/test_admin_ia_auth.py -q` (401, 403, 404 desligada, token fora do log)
- [x] 3.2 `GET/PUT /admin/ia/cadeia` com validação (formato, 1–5, sem duplicata) e avisos opcionais da lista pública (timeout curto, não bloqueia). Teste: `uv run pytest tests/unit/api/test_admin_ia_cadeia.py -q`
- [x] 3.3 `GET /admin/ia/estado`. Teste: `uv run pytest tests/unit/api/test_admin_ia_estado.py -q`
- [x] 3.4 Teste de integração: PUT e leitura pelo adaptador em até o TTL, sem reinício (relógio simulado). Teste: `uv run pytest tests/integracao/test_cadeia_editavel.py -q`

## 4. Migração

- [x] 4.1 Migração Alembic nova (`0023_roteamento_ia`, `down_revision = "0022_cards_dia21"`) criando `configuracao_operacional` e `ia_estado_modelo`, com downgrade. Atenção às 2 cabeças (Procrastinate): usar `alembic upgrade heads`. Arquivos: `migrations/versions/0023_roteamento_ia.py`. Teste: `uv run pytest tests/migrations -q` e `uv run alembic upgrade heads` num banco de teste
  - Executar antes de 1.1 e 2.4 na prática (os testes de integração precisam das tabelas).

## 5. Documentação

- [x] 5.1 Documentar `ADMIN_API_TOKEN`, a API, a cadeia padrão e o aviso de que modelo sem ZDR dá 404 e é pulado. Arquivos: `docs/deploy/` (runbook), `.env.example` (sem valores reais). Teste: `uv run pytest tests/docs -q` se houver; senão `openspec validate configuracao-operacional-admin`

## 6. Ritmo de resposta do WhatsApp

Feito na área administrativa: 6.1 em `adaptadores/configuracao/parametros.py` e 6.5. O padrão é o
das variáveis `ATRASO_DIGITACAO_*`. O cliente lê a faixa a cada envio, mas ainda não separa conversa
de agendados (6.2 e 6.3 parciais), sem auditoria de sessão (6.4) nem teste de integração próprio (6.6).

Ordem: 4.1 (migração) → 1.1 (tabela/cache) → 6.1 → 6.2 → 6.3 → 6.4 → 6.5 → 6.6. Seção 3 (autenticação admin, 3.1) antes de 6.5.

- [x] 6.1 Função pura `ler_ritmo(config) -> Ritmo` (dataclass `min_ms`, `max_ms`), validação `0 <= min <= max <= 30000`, inteiros, queda para 3000/6000 + aviso `ritmo_invalido`, banco fora → cache → padrão. Arquivos: novo `src/tehia/adaptadores/evolution/ritmo.py`. Teste: `uv run pytest tests/unit/evolution/test_ritmo.py -q` (válido, min>max, negativo, >30000, não inteiro, JSON quebrado, ausente, banco fora, 0/0)
- [ ] 6.2 `EvolutionCliente` passa a receber provedor de ritmo (em vez de `atraso` fixo) e `com_atraso`; sorteio `random.uniform`, `delay` em ms no corpo do `sendText`, timeout = base + atraso; sem `delay` se `com_atraso=False` ou 0/0. Arquivos: `src/tehia/adaptadores/evolution/cliente.py`. Teste: `uv run pytest tests/unit/evolution -q` (faixa respeitada com `random` fixado, timeout soma, sem delay nos agendados, 0/0, mudança de ritmo entre chamadas)
- [ ] 6.3 Composição com dois canais sobre o mesmo `httpx.AsyncClient`: `canal_conversa` (com ritmo) para o motor de conversa e o eco; `canal_agendado` (sem ritmo) para check-in, cards, guildas, bateria, lembretes. Remove `atraso=(3.0, 6.0)`. Arquivos: `src/tehia/apps/worker/composicao.py`. Teste: `uv run pytest tests/unit -q -k "composicao or canal"`
- [ ] 6.4 Auditar o caminho de resposta (`MotorConversa` → `enviar_texto`) e garantir que nenhuma sessão/transação de banco fique aberta durante o envio com atraso; mover o envio para depois do commit se preciso. Arquivos prováveis: `src/tehia/apps/worker/processador.py` e o módulo do motor. Teste: `uv run pytest tests/unit/conversa -q` (sessão falsa que falha se aberta durante o envio)
- [x] 6.5 `GET/PUT /admin/whatsapp/ritmo`, mesma dependência de autenticação da 3.1; validação 422; grava em `whatsapp.ritmo_resposta`. Arquivos: novo `src/tehia/apps/api/rotas/admin_whatsapp.py`, `src/tehia/apps/api/main.py`. Teste: `uv run pytest tests/unit/api/test_admin_whatsapp_ritmo.py -q` (401, 403, 404 desligada, 422, gravação, GET com origem `padrao` e `banco`)
- [ ] 6.6 Teste de integração: PUT do ritmo e a próxima resposta usa a nova faixa em até o TTL, sem reinício (relógio simulado). Teste: `uv run pytest tests/integracao/test_ritmo_editavel.py -q`

## 7. Observabilidade e painel Grafana

- [ ] 7.1 Log de envio com `latencia_ms` (webhook → envio concluído) e `atraso_ms`; incluir `atraso_ms` na lista de campos permitidos (ADR 0021). Reaproveitar os logs do lote `obs-logs`, sem duplicar. Arquivos: `src/tehia/observabilidade/logs.py`, `src/tehia/adaptadores/evolution/cliente.py`, `src/tehia/apps/worker/processador.py`. Teste: `uv run pytest tests/unit/observabilidade tests/unit/evolution -q -k "log or latencia"` (campo presente, sem texto/telefone/chave)
- [ ] 7.2 Dashboard Grafana versionado em `docs/deploy/grafana/latencia-whatsapp.json`: fonte `${DS_LOKI}` (Loki da VM 260), painéis p50/p95/máx de `latencia_ms` (`quantile_over_time ... | unwrap latencia_ms`), `atraso_ms` médio, respostas por janela e linhas da faixa alvo (variáveis `alvo_min_s`/`alvo_max_s`, padrão 3 e 6). Sem segredos, sem URL com credencial. Validar: `python3 -m json.tool docs/deploy/grafana/latencia-whatsapp.json` e `grep -inE "token|apikey|password|secret" docs/deploy/grafana/latencia-whatsapp.json` (deve não achar nada); importar no Grafana e conferir com `curl -s "http://<ip-do-loki>:3100/loki/api/v1/query" --data-urlencode 'query=...'` (somente leitura).
- [ ] 7.3 Runbook: documentar `whatsapp.ritmo_resposta`, a API, o aviso de risco de banimento com faixa baixa ou 0/0, e como importar o dashboard. Arquivos: `docs/deploy/` (runbook). Teste: `openspec validate configuracao-operacional-admin`
