# Plano: monitoramento e logs da Tehia

**Plano.** Parte dos logs já está no código (seção 1). O ping do worker, a conferência do WhatsApp e o vigia da API estão no código; para ligar, ver [monitor-externo.md](monitor-externo.md). Repo público: sem IP, host, URL de painel ou token aqui.

## Resumo

1. **No go-live:** vigia externo (Healthchecks.io, grátis) + worker que confere lembretes, fila e WhatsApp. Quase zero de RAM.
2. **Logo depois:** completar os logs seguros em JSON (card `logs-json-seguros`).
3. **Depois:** Grafana (ADR 0013), reaproveitando o coletor Alloy → Loki do projeto de referência, se o servidor de logs dele estiver no ar.
4. **Sem Prometheus no MVP:** os números saem do próprio Postgres.

## 1. Situação hoje

- O worker envia ping a `HEARTBEAT_URL` e o estado do WhatsApp a `MONITOR_WHATSAPP_URL`. Enquanto os checks não forem criados, a queda segue em silêncio.
- O healthcheck do worker (`python -m tehia.apps.worker.healthcheck`) confere o heartbeat do Procrastinate no banco (60 s): prova que o laço do worker roda, mas só marca o contêiner; não avisa ninguém.
- `restart: unless-stopped` reinicia quem **morre**, não quem fica "unhealthy".
- `/health` da API responde "ok" sem testar o banco.
- **Já feito:** `configurar_logs()` chamado na API e no worker (JSON, só campos permitidos), `hide_parameters=True` nos engines, `httpx`/`httpcore` em `WARNING`, access log sem `/health`.
- **Falta:** rotação de logs no Compose, nível de log da Evolution, filtro sobre o `logging` do Procrastinate e do uvicorn, eventos de transcrição e de erro de envio.
- Já existe no banco: tabela `eventos` (ex.: `captura.ia_chamada`, `checkin.enviado`) e tabelas do Procrastinate (jobs e heartbeat dos workers).

### Riscos de vazamento (tratar antes de centralizar log)

O filtro de campos (ADR 0021) só vale para o `structlog`. Passam por fora:

| Origem | O que pode sair |
|---|---|
| Procrastinate (nível INFO por padrão) | argumentos do job: IDs, ID da mensagem, horários |
| Exceção do SQLAlchemy | parâmetros da consulta: texto, telefone. `hide_parameters=True` já nos engines; conferir `migrations/env.py` |
| `httpx` em INFO | URL completa, **inclusive o token do heartbeat** (já em `WARNING`) |
| Access log do uvicorn | IP e `/g/{token}` |
| Evolution | telefone e conteúdo; o compose não define nível de log |

## 2. O que observar

| Sinal | Como medir | Alerta quando |
|---|---|---|
| Worker vivo | ping do worker ao vigia | sem ping por 5 min |
| Lembretes atrasados | jobs `disparar_evento_proativo` de lembrete, `todo`, vencidos | há algum há mais de 5 min |
| Fila | jobs `todo` vencidos (idade do mais antigo); `doing` preso | mais de 5 min; preso há 10 min |
| Jobs com falha | jobs `failed` na última hora | 1 ou mais |
| Sessão do WhatsApp | `GET /instance/connectionState/{nome}` | diferente de `open` em 2 leituras |
| Webhook | respostas 401/5xx; horário da última mensagem recebida | 5xx repetido; silêncio longo de dia (só painel no início) |
| API | `/health` | fora (só se houver rota pública) |
| IA | eventos `captura.ia_chamada` com `ok=false` e `captura.ia_limite` | falhas acima de 30% em 1 h, com 5+ chamadas |
| Transcrição | **não há evento hoje**: criar | mesma regra da IA |
| Custo de IA | `GET /api/v1/key` do OpenRouter (`usage_daily`, `limit_remaining`) | saldo do limite abaixo de 20% |
| Servidor | disco, RAM | disco acima de 85% |
| Deploy | notificação do Coolify e do GitHub Actions | falhou |

Os limiares são chute inicial: ajustar na primeira semana.

Custo: além do alerta, pôr **limite de gasto na chave** do OpenRouter. O custo do Groq se confere no console.

## 3. Opções

Em todas, o vigia externo é obrigatório. RAM e disco são **estimativas**, salvo onde indicado. Medir no servidor.

### A. Leve: vigia externo + logs no Coolify

- O quê: Healthchecks.io + conferências dentro do worker + logs do Docker vistos no Coolify.
- RAM extra: ~0. Disco: rotação de logs (ex.: 3 arquivos de 10 MB por serviço).
- Manutenção: quase nenhuma.
- **Não cobre:** histórico, gráficos, busca entre serviços. Logs somem quando o contêiner é recriado.

### B. Grafana próprio (Alloy → Loki → Grafana)

- **B1, reaproveitando** um Loki/Grafana já instalado: só um Alloy a mais (ou uma regra a mais no coletor existente).
  - RAM extra: ~100–250 MB. Disco: poucos GB em 14 dias, no nosso volume.
  - Manutenção: baixa a média.
- **B2, do zero:** Grafana (mínimo oficial 512 MB, para avaliação) + Loki (~300–500 MB; não achei mínimo oficial para instância única) + Alloy.
  - RAM extra: ~1 GB. Disco: 5–10 GB reservados.
  - Manutenção: média (atualizar 3 peças, ligar a retenção do Loki, que vem desligada, e proteger o acesso).
- Números do app: Grafana lê o Supabase com **usuário só de leitura**, em views sem dado pessoal.
- **Não cobre:** queda do servidor (se estiver nele, cai junto). Sem métricas de CPU/RAM sem coletar métricas também.

### C. Grafana Cloud (plano grátis)

- O quê: Alloy no servidor envia logs; o Grafana Cloud lê o Supabase e alerta.
- Limites oficiais hoje: 50 GB de logs/mês, 10 mil séries, 14 dias, 3 usuários.
- RAM extra: ~100–250 MB. Disco: quase nada.
- Manutenção: baixa.
- **Não cobre:** mais de 14 dias. Dados saem do país (citar no aviso de privacidade). Limites do plano podem mudar.

### Fora da lista

- **Prometheus:** só quando precisar de métrica que o banco não dá. Padrão dele: 15 dias, 1–2 bytes por amostra.
- **Uptime Kuma:** tem monitor do tipo push e alerta no Telegram. No mesmo servidor, **não avisa se o servidor cair**. Só faria sentido em outra máquina. RAM não publicada oficialmente.

## 4. Recomendação

**A no go-live; depois B1.** Se não houver Loki/Grafana no ar para reaproveitar, **C** (menos manutenção que B2).

- O risco maior é o lembrete sumir sem aviso. A opção A resolve isso sem Grafana.
- Para 10 pessoas, montar Grafana do zero custa mais do que entrega.

## 5. Alertas

- **Canal:** Telegram do dono; e-mail de reserva. **Nunca o WhatsApp da Tehia** (é o que pode ter caído).
- **Texto:** só o nome do problema e o horário. Sem dado de usuário.
- **Três checks no Healthchecks.io** (o plano grátis permite 20):

| Check | O worker faz | Dispara quando |
|---|---|---|
| `worker` | ping por minuto | ping some |
| `lembretes-e-fila` | ping se ok, `/fail` se atrasado ou com falha | `/fail` ou silêncio |
| `whatsapp` | ping se `open`, `/fail` se não | `/fail` ou silêncio |

**Vigia externo:** o servidor só **envia** pings. Se cair o servidor, a internet, a luz ou o worker, o ping para e o Healthchecks avisa de fora. Nenhuma porta precisa ser aberta.

Limites do vigia:
- Não cobre queda só da API nem só do nginx. Se `/health` for público, somar um monitor HTTP externo.
- Não prova que a mensagem chegou no celular. O smoke com o telefone de teste continua.

**Atenção:** o worker roda 1 job por vez (padrão; o compose não muda). Um envio longo atrasa o ping. Por isso a tolerância sugerida é 5 min.

## 6. Logs

### Formato

Uma linha JSON por evento, no stdout, horário UTC:

```json
{"timestamp":"…","nivel":"error","servico":"worker","evento":"checkin.falha","tipo":"TimeoutError","versao":"abc123"}
```

- Campos: os de `CAMPOS_PERMITIDOS`, mais `nivel`, `servico`, `tarefa`, `id_job`, `tentativa`, `status_http`.
- Uvicorn, Procrastinate e `httpx` passam pelo mesmo filtro, ou ficam em `WARNING`.
- Erro: só o tipo da exceção e o código. Traceback apenas sem valores.

### Nunca logar

- Texto de mensagem, áudio, transcrição.
- Telefone, JID do WhatsApp, nome.
- Descrição de tarefa, meta, respostas da bateria (tarefas podem revelar saúde: LGPD, dado sensível).
- Prompt e resposta da IA.
- Chaves, tokens, senhas, `DATABASE_URL`, `HEARTBEAT_URL`, QR, link de ranking.
- Corpo de webhook ou de resposta de API externa.
- Hash do telefone (dá para adivinhar por força bruta).

UUID interno do usuário: só se indispensável; continua sendo dado pessoal pseudonimizado.

### Segunda barreira no coletor

- O coletor de referência mascara telefone, e-mail, documento e segredo. Para a Tehia, **somar regra para JID** (`…@s.whatsapp.net`, número com DDI).
- Não enviar os logs da `evolution`, `evolution-db` e `redis` sem antes inspecionar o que sai em dev. Começar só com `api`, `worker` e `migrar`.
- O coletor lê o socket do Docker (controle total do host): sem porta publicada.

### Retenção

| Onde | Prazo |
|---|---|
| Docker no servidor | rotação por tamanho (3 × 10 MB) |
| Loki / Grafana Cloud | 14 dias |
| Alertas no Healthchecks | histórico curto do próprio serviço (100 registros por check) |

Tabelas do banco (`eventos`, jobs) não são log: a retenção delas é decisão à parte.

## 7. Fases

### Fase 0: não falhar em silêncio (antes dos convidados)

| Tarefa | Pronto quando |
|---|---|
| 0.1 Decidir o vigia (card `deploy-monitor-externo`) | decisão anotada |
| 0.2 Ping do worker (card `deploy-heartbeat-worker`), sem a URL aparecer em log | testes passam; o token não sai no stdout |
| 0.3 Conferir lembretes, fila e falhas no banco | teste com job atrasado gera `/fail` |
| 0.4 Conferir a sessão do WhatsApp | teste com estado ≠ `open` gera `/fail` |
| 0.5 Criar os 3 checks e o Telegram (dono) | alerta de teste chega no celular |
| 0.6 Ensaio em dev: parar o worker (checks de dev separados) | alerta em até 6 min |
| 0.7 Limite de gasto na chave do OpenRouter (dono) | limite visível no painel |
| 0.8 Notificações de falha no Coolify e GitHub (dono) | mensagem de teste chega |

### Fase 1: log seguro

| Tarefa | Pronto quando |
|---|---|
| 1.1 Chamar `configurar_logs()` na API e no worker (**feito**) | stdout em JSON |
| 1.2 Cobrir uvicorn, Procrastinate e `httpx` | teste captura stdout: sem telefone, texto ou token |
| 1.3 `hide_parameters=True` no engine (**feito**; falta o teste com erro forçado) | erro forçado não mostra valores |
| 1.4 Rotação de logs no compose de produção | configuração renderizada mostra o limite |
| 1.5 Reduzir o log da Evolution (`LOG_LEVEL`, `LOG_BAILEYS`) | amostra em dev sem telefone nem conteúdo |
| 1.6 Eventos de transcrição e de erro de envio | aparecem na tabela `eventos` |

### Fase 2: Grafana

| Tarefa | Pronto quando |
|---|---|
| 2.1 Confirmar o que existe no projeto de referência (dono) | B1 ou C escolhido |
| 2.2 Coletor para o projeto Theia, com a regra de JID | log de teste aparece mascarado |
| 2.3 Usuário só de leitura e views no Supabase (ok do dono) | não lê tabela com texto ou telefone |
| 2.4 Um painel: lembretes, fila, falhas, IA, custo | abre no celular |
| 2.5 Alertas de erro e de IA no Grafana | alerta de teste chega no Telegram |
| 2.6 Retenção de 14 dias | log mais antigo é apagado |

### Fase 3: só se precisar

Métricas de CPU/RAM, Prometheus, vigia em segunda máquina.

## 8. Cards e documentos: reaproveitar e conflitos

| Item | Observação |
|---|---|
| `deploy-heartbeat-worker` | Reaproveitar (0.2). Falta: não vazar a URL no log do `httpx`; o aviso de falha de rede só aparece bem com a fase 1. Fases 0.3 e 0.4 pedem card novo |
| `deploy-monitor-externo` | Reaproveitar. Tolerância de 3 min pode dar alarme falso (sugiro 5). Tarefa 4 cita "ambiente de teste": só há dev e produção. Prevê 1 check; sugiro 3 |
| `deploy-runbook-operacao` | Incluir "alerta X → fazer Y" |
| `deploy-smoke-teste-ambiente` | O healthcheck do worker não prova que ele processa: o passo da mensagem é o que vale |
| `deploy-coolify-go-live` | Exige heartbeat/monitor no go-live; a produção está no ar sem eles |
| `deploy-compose-validacao-ci` | Cobre validar as mudanças de compose |
| ADR 0013 | Grafana aceito; falta decidir nuvem ou próprio |
| ADR 0021 | Ainda `proposed`; vale só para `structlog` e a lista de campos precisa crescer |

## 9. Decisões e perguntas em aberto

**Decidido pelo dono (21/12/2026):**
- O monitor entra no go-live (deixa de estar "adiado").
- Alerta pelo Telegram.
- O Loki/Grafana do projeto de referência está no ar: Fase 2 segue pela opção B1.

**Em aberto:**
1. Healthchecks.io ou UptimeRobot? (Recomendo Healthchecks.io.)
2. O Grafana de referência fica na mesma máquina? Tem folga de RAM e disco?
3. 14 dias de log bastam?
4. Quem age se o alerta vier e você não puder?

## Não verificado

- Servidor real: RAM e disco livres, se o Grafana/Loki de referência está rodando, notificações do Coolify.
- Os riscos de vazamento vêm da leitura do código e das bibliotecas, sem amostra de log de produção.
- Nível de log padrão e saída real da Evolution v2.3.8 (as variáveis foram vistas no exemplo da 2.3.7).
- Plano grátis do UptimeRobot; custo do Groq; tolerância mínima do Healthchecks.
- Acesso do Grafana Cloud ao Postgres do Supabase (rede e TLS).

## Fontes

- [Preços do Grafana Cloud](https://grafana.com/pricing/)
- [Requisitos do Grafana](https://grafana.com/docs/grafana/latest/setup-grafana/installation/)
- [Dimensionamento do Loki](https://grafana.com/docs/loki/latest/setup/size/) e [retenção](https://grafana.com/docs/loki/latest/operations/storage/retention/)
- [Consumo do Alloy](https://grafana.com/docs/alloy/latest/introduction/estimate-resource-usage/)
- [Armazenamento do Prometheus](https://prometheus.io/docs/prometheus/latest/storage/)
- [Uptime Kuma](https://github.com/louislam/uptime-kuma)
- [Healthchecks.io: planos](https://healthchecks.io/pricing/) e [sinal de falha](https://healthchecks.io/docs/signaling_failures/)
- [Limites da chave no OpenRouter](https://openrouter.ai/docs/api/reference/limits)
