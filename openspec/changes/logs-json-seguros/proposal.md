# Proposta

## Why

O filtro de campos da ADR 0021 não está em vigor: `configurar_logs()` existe e nunca é chamada. E mesmo chamada, só cobre o `structlog`. Conferido no código:

- A CLI do Procrastinate configura o log raiz em INFO; o worker registra cada job com os argumentos (ex.: ID da mensagem do WhatsApp e ID do usuário).
- Nesse nível, o `httpx` registra a URL completa no worker (hoje sem token; passaria a incluir o do heartbeat).
- O engine do SQLAlchemy (`adaptadores/banco/sessao.py` e `migrations/env.py`) não usa `hide_parameters=True`; o traceback de erro mostra os parâmetros. A mensagem do próprio Postgres também pode trazer valores (`DETAIL`), o que essa opção não cobre.
- O access log do uvicorn está ligado e inclui `/g/{token}`.
- O Compose não define nível de log da Evolution (conteúdo da saída ainda não verificado) nem rotação.

Motivação: `docs/deploy/plano-monitoramento-logs.md` (fase 1). Feito antes de centralizar qualquer log.

## What Changes

- Log em uma linha JSON por evento, na API e no worker, com lista de campos permitidos aplicada também às bibliotecas.
- Fechar os vazamentos acima; rotação de logs no Compose; reduzir o log da Evolution.
- Eventos `captura.transcricao_chamada` e de erro de envio na tabela `eventos`.

## Fora do escopo

- Grafana, Loki, Alloy, painéis, máscara no coletor e retenção central (fase 2: usar o Grafana/Loki já existente).
- Alertas (changes de monitor).
- Retenção das tabelas do banco.

## Capabilities

### New Capabilities
- `logs-seguros`: formato JSON e garantia de que dado pessoal e segredo não saem nos logs.

## Impact

`observabilidade/logs.py`, composições da API e do worker, engine do banco, `migrations/env.py`, os dois Composes e o Dockerfile (coordenar com `deploy-pipeline-producao`), testes. Sem migração.
