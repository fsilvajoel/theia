# Design

## Context

O worker roda com concorrência 1 (padrão do Procrastinate; o Compose não muda). As tarefas periódicas usam `app.periodic`.

## Decisions

1. **Ping pela própria fila.** A tarefa periódica só roda se o worker estiver processando; um laço paralelo continuaria pingando com a fila travada. Custo: um envio longo atrasa o ping, por isso a tolerância no vigia é de 5 min.
2. **Um job por minuto, sem acúmulo.** Usar `queueing_lock` fixo para não empilhar pings com a fila atrasada.
3. **Porta + adaptador.** Sinal `ok` ou `falha` (sufixo `/fail` do Healthchecks.io) atrás de uma porta; o domínio não conhece `httpx`. Timeout curto (até 5 s).
4. **URL como segredo.** `SecretStr`; `httpx` e `httpcore` em WARNING já nesta change, sem esperar `logs-json-seguros`. O aviso de falha registra só o tipo da exceção (a mensagem do `httpx` pode conter a URL).

## Risks / Trade-offs

- O ping não prova que a mensagem chegou no celular: o smoke com o telefone de teste continua.
- Queda só da API não é coberta.
