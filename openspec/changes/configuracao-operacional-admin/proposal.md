# Proposta: configuração operacional editável pelo administrador (modelos de IA e ritmo do WhatsApp)

## Why

A IA usa a OpenRouter com dois modelos fixos em constante (`MODELO_PRINCIPAL_PADRAO` e `MODELO_RESERVA_PADRAO` em `src/tehia/adaptadores/openrouter/ia.py`); `apps/worker/composicao.py` (~linha 505) não passa nenhum. Trocar de modelo exige deploy. Problemas conferidos no código:

- `_deve_usar_reserva` só aciona a reserva em `timeout`, `transporte`, `http_429` e `http_5xx`. **402** (sem crédito) e **404** (modelo sem endpoint ZDR ou removido) não acionam e falham em silêncio. Em produção, um 402 derrubou a extração de tarefas sem aparecer em log.
- Toda chamada envia `provider = {zdr: true, data_collection: "deny", require_parameters: true}`. Modelo sem endpoint ZDR devolve 404.
- `ConfiguracaoTabela` (`adaptadores/configuracao/adaptador.py`) **não serve como está**: o nome diz tabela, mas `set` é um stub (`...`), o cache nunca é preenchido e não há tabela de configuração nas migrações (0012 a 0022). Só lê atributo do `settings` (ambiente).

O lote `obs-logs` (change `logs-json-seguros` e branches `router/obs-*`) já adiciona logs estruturados nesse adaptador. Esta change **assume** esses logs e não os duplica.

## Why (ampliação: ritmo do WhatsApp)

Pedido do Joel: "no mesmo painel vamos configurar qual o tempo médio de resposta do WhatsApp; hoje oscila entre 3 e 6 segundos." Hoje o atraso é fixo no código: `EvolutionCliente(settings, atraso=(3.0, 6.0))` em `apps/worker/composicao.py` (~linha 516), sorteado a cada envio e repassado como `delay` ao `sendText`. Trocar a faixa exige deploy. O mesmo cliente é compartilhado por conversa, check-ins, cards e lembretes, então **todos** esperam 3 a 6 s, inclusive envios agendados, onde o atraso só ocupa tempo do worker.

**Premissas a confirmar com o Joel:** (a) "tempo médio de resposta" vira uma **faixa** `min_ms`/`max_ms` editável (não um alvo único), aplicada como atraso e "digitando…" antes de cada resposta de conversa; também humaniza o canal não oficial; (b) a latência **real** (webhook até envio) é medida pelo campo `latencia_ms` dos logs e comparada com a faixa num painel Grafana.

## What Changes

- Cadeia **ordenada** de modelos (lista, não mais 1+1). Padrão do código: `deepseek/deepseek-v4.1-flash`, `openai/gpt-6-luna`, `z-ai/glm-5.3:free` (rede de segurança, gratuita e com ZDR).
- Cada passo é tentado se o anterior falhar por 402, 404, 429, 5xx, timeout ou transporte. Resposta inválida (JSON quebrado) **não** avança.
- A cadeia fica em Postgres, editável sem redeploy, lida em tempo de execução com cache curto (padrão 45 s) e com queda segura para a cadeia padrão do código.
- API administrativa no FastAPI (listar/atualizar a cadeia, ver último modelo que respondeu e último erro por modelo), protegida por token de administrador em variável de ambiente nova `ADMIN_API_TOKEN`; desligada se ausente.
- **Ritmo de resposta do WhatsApp** na mesma tabela e no mesmo cache: chave `whatsapp.ritmo_resposta` (`{"min_ms","max_ms"}`, 0 a 30 s, `min <= max`, padrão 3000/6000 = comportamento de hoje), API `GET/PUT /admin/whatsapp/ritmo` com a mesma autenticação. O atraso vale só para resposta de conversa; lembretes e check-ins deixam de receber o atraso de 3 a 6 s.
- **Painel Grafana** (JSON versionado em `docs/deploy/grafana/`) comparando a latência real (`latencia_ms`, Loki da VM 260) com a faixa alvo.
- Implementa de verdade a configuração em banco (`ConfiguracaoPort.set` hoje é stub) com tabela mínima e migração Alembic.

## Fora do escopo

- UI/portal de edição (consome a API depois). O WhatsApp é só canal e não edita a configuração.
- Meta de latência com alerta; limites por hora/dia de envio (anti-banimento além do atraso); presença contínua (`sendPresence`) fora do envio.
- A chave `OPENROUTER_API_KEY`: continua só em variável de ambiente; o banco guarda apenas IDs de modelo.
- Os logs estruturados do adaptador (change `logs-json-seguros`/`obs-logs`); aqui só se acrescentam códigos e campos aos eventos já previstos.
- Alterar as regras de privacidade: ZDR, `data_collection: deny` e `require_parameters` continuam forçados em toda chamada.
- Escolha por tarefa (modelo diferente para extração e para conversa), custo por chamada e painel de gasto.
- Gerenciamento geral de parâmetros operacionais (change `gerenciamento-configuracoes-operacionais`, que também usa `ConfiguracaoPort`; esta change entrega só o mínimo necessário e não a substitui). Nada de crise.

## Capabilities

### New Capabilities
- `ritmo-resposta-whatsapp`: faixa de atraso editável, aplicada pela Evolution, API administrativa e painel de latência.
- `roteamento-modelos-ia`: cadeia ordenada de modelos com fallback, leitura em banco com cache e padrão seguro, e API administrativa.

## Impact

- Código provável: `adaptadores/evolution/cliente.py`, `apps/worker/composicao.py`, `apps/worker/processador.py`, `observabilidade/logs.py` (campo `atraso_ms`), `adaptadores/openrouter/ia.py`, `adaptadores/configuracao/adaptador.py`, `shared/portas/configuracao.py`, `apps/worker/composicao.py`, nova rota em `apps/api/rotas/`, `settings.py`, uma migração.
- **Depende do merge do lote `obs-logs`** (toca `openrouter/ia.py`, `evolution/cliente.py` e `processador.py`, e adiciona `latencia_ms`).
- Documentação e painel: `docs/deploy/` e `docs/deploy/grafana/` (variável nova e uso da API).
