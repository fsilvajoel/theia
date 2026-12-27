# Design

## Context

Três fontes de log: `structlog` (app), `logging` da biblioteca padrão (uvicorn, Procrastinate, `httpx`, SQLAlchemy) e os contêineres de terceiros. Só a primeira tem filtro previsto, e hoje desligado.

## Decisions

1. **Um funil só.** O `logging` padrão passa pelo mesmo formatador JSON. De registros de terceiros saem apenas origem, nível, tipo da exceção e campos permitidos; a mensagem livre é descartada. Alternativa descartada: mascarar por expressão regular (lista de bloqueio, contra a ADR 0021).
2. **Procrastinate.** Extrair só `tarefa`, `id_job` e `tentativa`; o `extra` do job inclui `args` e `lock`, que MUST NOT ser copiados.
3. **Ordem de inicialização.** A CLI do Procrastinate importa o app antes de chamar `basicConfig`; a configuração feita na importação deve prevalecer. Verificar com teste de subprocesso usando a CLI real.
4. **Exceções.** Só o tipo e o código; nada de `str(erro)` nem traceback com mensagem. `hide_parameters=True` fica como segunda barreira.
5. **Access log do uvicorn desligado.** Se precisar, um log próprio só com rota-modelo e status.
6. **Campos.** `CAMPOS_PERMITIDOS` ganha `nivel`, `servico`, `tarefa`, `id_job`, `tentativa` e `status_http`; chamadas atuais que passam o nome do evento como argumento posicional devem continuar gerando `evento`.

## Risks / Trade-offs

- Descartar mensagens dificulta depurar; o tipo do erro e o `id_job` permitem achar o caso no banco.
- As variáveis de log da Evolution (`LOG_LEVEL`, `LOG_BAILEYS`) precisam ser confirmadas na versão v2.3.8.
