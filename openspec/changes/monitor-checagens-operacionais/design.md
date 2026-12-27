# Design

## Context

Os lembretes são jobs `disparar_evento_proativo` com `fluxo = "lembrete"` nos argumentos e `scheduled_at`. O worker processa um job por vez.

## Decisions

1. **Uma tarefa periódica só.** Estende a de `deploy-heartbeat-worker`; cada conferência é isolada, e a falha de uma não impede o ping nem as outras.
2. **Ler o Postgres que já existe.** Contagens e idades em `procrastinate_jobs` e `procrastinate_events` (esta dá o horário da falha), sem carregar `args` para a aplicação. Alternativa descartada: Prometheus.
3. **Fila travada se denuncia pelo silêncio.** Com um job preso, a conferência não roda e os checks param de receber ping. A regra de `doing` pega o job órfão deixado por um worker reiniciado.
4. **Erro na conferência não é `ok`.** Se não der para medir (banco, Evolution ou OpenRouter fora), envia `/fail` no `whatsapp`; nos checks `lembretes-e-fila` e `ia`, não envia nada, e o silêncio alerta depois de 5 min.
5. **Contagem de 2 leituras em memória.** Reinício do worker zera a contagem (atraso de 1 min, aceito).
6. **Check `ia` separado.** O plano previa 3 checks; o quarto evita que saldo baixo esconda ou se confunda com lembrete atrasado.

## Risks / Trade-offs

- Job `failed` mantém o alerta por 1 h.
- Lembrete descartado pela própria regra de atraso termina com sucesso e não aparece como atrasado.
- Os campos de `GET /api/v1/key` precisam ser confirmados na documentação oficial antes de implementar.

## Open Questions

- Chave sem limite configurado: proposto sinalizar falha (o limite é obrigatório em produção).
