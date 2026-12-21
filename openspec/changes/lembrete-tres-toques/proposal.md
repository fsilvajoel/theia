# Proposal

## Why

O fluxo de lembretes da base precisa ser confiável e não insistente, inclusive depois de uma queda do homeserver ou da internet. `docs/etapa8_implementacaoMVP.md` §2 prevê os três toques, o teto inteligente e a recuperação de atrasos; `docs/deploy_homeserver_coolify.md` §5 define a janela de recuperação de até 2 h, sem rajadas.

## What Changes

- Especifica um limite de três envios por ocorrência, as respostas disponíveis (Fiz / Adiar 15 min / Hoje não) e o cancelamento dos envios pendentes após “Fiz”.
- Reduz o ritmo depois de dois lembretes consecutivos sem resposta.
- Define recuperação idempotente de lembretes atrasados em até 2 h e descarte dos mais antigos, sem envio em rajada.
- Torna a política de redução e o espaçamento de recuperação ajustáveis pelo gerenciamento do sistema, sem fixar valores no código.
- Mantém interpretação por código, tom acolhedor e a enquete com resposta numerada como reserva.

## Out of Scope

- Criar ou alterar o motor genérico de conversação, a porta do canal ou a fila Procrastinate.
- Redefinir o fluxo de captura, pontuação ou check-in.
- Qualquer trabalho de protocolo de crise: cancelado, crise fora do MVP (decisão do Joel, 16/12/2026).
- Fixar no código os valores da redução de ritmo ou do espaçamento de recuperação; eles serão administrados por configuração.
- Alterar código, migrações ou documentos existentes nesta change.

## Capabilities

### New Capabilities
- `lembretes-tres-toques`: limites, respostas, cancelamento, redução de ritmo e recuperação de lembretes.

## Impact

- Depende da base de agendamento e processamento proativo e dos fluxos existentes.
- Complementa TD-01/TD-02 em `docs/planejamento/cards-desafio-21-dias.md` para a conclusão “Fiz” e seu efeito sobre pontos, sem duplicar esses cards.
- A configuração desses parâmetros é coberta por `gerenciamento-configuracoes-operacionais`, com S9 como base até o painel previsto na ADR 0014.
