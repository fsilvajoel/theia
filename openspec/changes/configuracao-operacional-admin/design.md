# Design

> Escopo ampliado: além da cadeia de modelos (decisões 1 a 9), a change cobre o ritmo de resposta do WhatsApp (decisões 10 a 16).

## Context

`OpenRouterIA._pedir` tenta `modelo_principal` e, em falha elegível, `modelo_reserva`. A elegibilidade é decidida por `_deve_usar_reserva`. API e worker são processos separados, então "último modelo que respondeu" precisa de armazenamento compartilhado (Postgres), não de memória.

## Decisions

1. **Cadeia como lista.** `OpenRouterIA` recebe um provedor de cadeia (função/objeto que devolve `Sequence[str]`), consultado a cada chamada. `modelo_principal`/`modelo_reserva` saem. `CADEIA_PADRAO` fica no código como constante de segurança.
2. **Quem avança.** Avançam: `http_402`, `http_404`, `http_429`, `http_5xx`, `timeout`, `transporte`. Mais 401/403 da OpenRouter **não** avançam (chave inválida vale para todos os modelos; falha rápida e log). **Resposta inválida/JSON quebrado não avança**: é falha de conteúdo, não de disponibilidade; tentar o próximo multiplicaria custo e latência, e esconderia um problema de prompt. O erro é registrado e a resposta amigável sai como hoje. Reavaliar se os logs mostrarem JSON quebrado frequente em um modelo específico (basta tirá-lo da cadeia).
3. **ZDR e 404.** O ZDR forçado continua. Modelo sem endpoint ZDR devolve 404; isso é tratado como falha de passo: pula para o próximo e registra `codigo=http_404` (log do lote `obs-logs`). Consequência: um modelo digitado sem ZDR é silenciosamente inútil, mas visível em "último erro por modelo".
4. **Armazenamento.** Tabela mínima `configuracao_operacional(chave text pk, valor text not null, atualizado_em timestamptz not null)`, com a chave `ia.cadeia_modelos` e valor JSON (lista de strings). Implementa `ConfiguracaoTabela.get/set` de verdade (hoje `set` é stub e o cache nunca é preenchido); a tabela é genérica para a change `gerenciamento-configuracoes-operacionais` reutilizar. Segundo ponto: tabela `ia_estado_modelo(modelo text pk, ultimo_sucesso_em, ultimo_erro_codigo, ultimo_erro_em)`, upsert por chamada com no máximo uma escrita por modelo a cada 30 s por processo (evita escrita por mensagem). Só códigos e horários; nunca texto de usuário, prompt ou resposta. "Por provedor" no pedido vira "por modelo"; o provedor é o prefixo do ID.
5. **Cache.** TTL de 45 s (configurável 30–60 s no código) por processo. Valor ausente, JSON inválido, lista vazia ou item inválido cai na `CADEIA_PADRAO` e gera log de aviso (código `cadeia_invalida`, sem o valor). Falha de leitura do banco: usa o último valor em cache; sem cache, usa o padrão.
6. **API administrativa** (`/admin/ia/...`, só existe se `ADMIN_API_TOKEN` estiver definido; senão as rotas não são montadas e respondem 404):
   - `GET /admin/ia/cadeia`: cadeia efetiva, origem (`banco` ou `padrao`), `atualizado_em`.
   - `PUT /admin/ia/cadeia`: corpo `{"modelos": [...]}`.
   - `GET /admin/ia/estado`: último sucesso e último erro por modelo.
   - Autenticação: `Authorization: Bearer <token>`, comparação com `hmac.compare_digest`; ausente → 401, errado → 403. O token nunca é logado nem devolvido; o corpo do PUT só tem IDs. Alternativa descartada: reutilizar a autenticação do futuro painel (ADR 0014, MFA): ainda não existe; o token é ponte até lá.
7. **Validação ao salvar.** Cada ID casa `^[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._:-]*$` (aceita sufixo `:free`), 1 a 5 itens, sem duplicata (comparação em minúsculas). Inválido → 422 e nada é gravado. Checagem opcional contra a lista pública `GET https://openrouter.ai/api/v1/models`: **só aviso** no corpo da resposta (`avisos`), nunca bloqueia (a lista pode estar fora do ar ou atrasada); falha na consulta vira aviso, com timeout curto.
8. **Segredos.** `OPENROUTER_API_KEY` segue só no ambiente. Nenhum log ou resposta contém chave, token admin ou texto de usuário. `__repr__` de `OpenRouterIA` continua sem a chave.
9. **Concorrência.** `PUT` grava com `INSERT ... ON CONFLICT DO UPDATE`; última escrita vence. Aceito: um único administrador.

10. **Mecanismo do atraso: campo `delay` do `sendText` (já usado hoje).** Conferido na documentação da Evolution API v2 (ctx7, `/evolution-foundation/evolution-api`): `sendText` aceita `delay` (ms); a Evolution assina a presença do contato, envia `composing`, espera o `delay` (em blocos de 20 s), envia `paused` e só então entrega. Isto já dá o "digitando…" sem outra chamada. `POST /chat/sendPresence/{instance}` (`options.delay`, `presence` = `composing`/`recording`) existe, mas exigiria uma segunda chamada HTTP por resposta e não adiciona nada; fica descartado. `asyncio.sleep` no worker também: ocuparia a tarefa e não mostra "digitando…".
11. **Chave e formato.** `whatsapp.ritmo_resposta` na `configuracao_operacional`, valor JSON `{"min_ms":3000,"max_ms":6000}`, lido pelo mesmo cache de 45 s (decisão 5). Padrão do código = 3000/6000 (igual a hoje). Validação: inteiros, `0 <= min_ms <= max_ms <= 30000` (a Evolution parte em blocos de 20 s, e acima de 30 s o timeout HTTP e o retry da fila ficam perigosos). Valor inválido ou ausente → padrão + aviso `ritmo_invalido`; banco fora → último cache → padrão. `0/0` desliga o atraso (permitido, mas a doc avisa do risco de banimento no canal não oficial).
12. **Onde aplicar.** `EvolutionCliente` hoje recebe `atraso: tuple[float,float] | None` fixo. Passa a receber um provedor `Callable[[], Awaitable[Ritmo]]` (ou o `ConfiguracaoPort`) e a assinatura de envio ganha o parâmetro `com_atraso: bool`. O sorteio continua `random.uniform(min,max)` e o timeout HTTP continua `base + espera`. `CanalPort` não muda: quem decide é a composição, que cria **dois clientes** sobre o mesmo `httpx.AsyncClient`: `canal_conversa` (com ritmo) e `canal_agendado` (sem ritmo), injetados nos consumidores certos. Alternativa descartada: flag por chamada em `CanalPort.enviar_texto`, que espalharia a decisão por todos os chamadores.
13. **Nunca bloquear o worker.** A espera acontece dentro da Evolution; do lado do worker é uma chamada HTTP `await` (não bloqueia o loop, outras tarefas rodam). O que precisa ser garantido é que **nenhuma conexão/transação do banco fique aberta durante essa chamada**. Achado: `apps/worker/checkin.py` (~linha 195) envia dentro de `async with abrir_escopo()`, ou seja, com a sessão aberta; com `delay` de até 30 s isso seguraria uma conexão do pool. Como o check-in sai sem atraso (decisão 14), o risco some ali; para a conversa, a task 2.4 audita o caminho `MotorConversa` → envio e move o envio para depois do commit se houver sessão aberta. Teste com sessão falsa que falha se estiver aberta durante o envio.
14. **Lembretes e check-ins não sofrem o atraso de conversa.** Decisão: o "tempo de resposta" só faz sentido para quem respondeu a uma mensagem; um lembrete agendado não é resposta, e esperar 3 a 6 s por envio só ocupa o worker (e, hoje, a sessão no check-in). A proteção anti-rajada deles continua sendo `ESPACAMENTO_ENVIOS_SEGUNDOS` (2 s, `apps/worker/espacamento.py`). Efeito colateral aceito: a "digitando…" some nos agendados. Risco: parte do argumento anti-banimento original (3 a 6 s antes de **cada** envio) enfraquece para lembretes em lote; mitigado pelo espaçamento fixo. Se o Joel preferir manter o atraso nos agendados, basta usar `canal_conversa` neles (uma linha na composição).
15. **API.** `GET/PUT /admin/whatsapp/ritmo` em `apps/api/rotas/admin_whatsapp.py`, mesma dependência de autenticação da decisão 6 (Bearer, `compare_digest`, 401/403, 404 se `ADMIN_API_TOKEN` ausente), mesma gravação `INSERT ... ON CONFLICT DO UPDATE`. Corpo/resposta só com números; `GET` devolve `min_ms`, `max_ms`, `origem` (`banco`/`padrao`), `atualizado_em`.
16. **Observabilidade: alvo x real.** O processador já loga `mensagem.processada` com `latencia_ms` (tempo do motor; hoje não inclui o envio nem o atraso, pois o envio ocorre dentro do motor, e o lote `obs-logs` amplia isso). Esta change exige que o log de envio traga `latencia_ms` (webhook → envio concluído) e `atraso_ms` (atraso sorteado); `atraso_ms` precisa entrar na lista de campos permitidos (ADR 0021, `observabilidade/logs.py`). O dashboard Grafana (`docs/deploy/grafana/latencia-whatsapp.json`, fonte de dados Loki `http://192.168.31.60:3100` na VM 260, referenciada por variável `${DS_LOKI}`, sem segredos) traz: p50/p95/máx de `latencia_ms` por janela (`quantile_over_time` sobre `unwrap latencia_ms`), `atraso_ms` médio, contagem de respostas e linhas da faixa alvo. A faixa alvo no painel é uma constante editada no JSON/variável do dashboard; ler a configuração do banco no Grafana fica fora (exigiria acesso ao Postgres, ver `plano-monitoramento-logs.md`, opção B1). Diferença esperada: `latencia_ms` real = atraso configurado + tempo do motor/IA + rede; o painel mostra os três quando `atraso_ms` estiver logado.

## Risks / Trade-offs

- Token único compartilhado é frágil (sem MFA nem auditoria por pessoa). Mitigação: API desligada por padrão, rede interna/Cloudflare Access na frente, rotação trocando a variável.
- Cadeia errada por engano (ex.: só modelos sem ZDR) derruba a IA; mitigação: validação, aviso e a rede de segurança do padrão só entra quando o valor é inválido, não quando os modelos falham. Considerar anexar o último modelo padrão automaticamente: descartado por esconder a configuração real.
- Sem fallback em JSON quebrado, um modelo ruim degrada respostas até alguém editar a cadeia.
- Conflito de arquivo com `obs-logs`: executar só depois do merge (`openrouter/ia.py`, `evolution/cliente.py`, `processador.py`).
- Atraso longo (até 30 s) + retry da fila: se o envio estourar o timeout, a fila repete e a pessoa pode receber duplicada. Mitigação: timeout = base + atraso (já é assim hoje) e teto de 30 s.
- Uma faixa muito baixa ou 0/0 aumenta o risco de banimento no canal não oficial; a API aceita (decisão do administrador) e a doc avisa.
- A edição do alvo no painel Grafana é manual e pode divergir do valor no banco.

## Open Questions (decisões do Joel)

- Confirmar a interpretação: "tempo médio" = faixa `min_ms`/`max_ms` com atraso e "digitando…" antes do envio (e não um alvo de latência total, que incluiria o tempo da IA)?
- Lembretes e check-ins sem o atraso de 3 a 6 s (decisão 14): ok, ou manter o atraso neles também?
- Teto de 30 s e permitir `0/0` (sem atraso): ok?
- A faixa alvo do Grafana pode ser constante editada à mão no dashboard, ou o Joel quer ler do banco (exige usuário só leitura no Postgres)?
- Há meta/alerta de latência (ex.: p95 acima de X s avisa no Telegram) ou só visualização?

- Quem é o administrador e quantas pessoas editam a cadeia (define se um token único basta)?
- Onde guardar `ADMIN_API_TOKEN` (Coolify, cofre) e quem o rotaciona?
- Haverá UI/portal depois? Quando a ADR 0014 (painel com MFA) existir, a API passa a usar essa autenticação?
- Concordar que JSON quebrado não avança na cadeia (decisão 2).
- A API deve ficar exposta só na rede interna ou também pelo Cloudflare Tunnel (com Access)?
