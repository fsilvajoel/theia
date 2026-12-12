# Proposal

## Why

A lista de termos de crise é hoje um rascunho técnico, e MC-10 exige revisão de psicólogo antes de ser considerada pronta. `docs/planejamento/cards-motor-conversacao.md` MC-10/MC-11 e `docs/etapa8_implementacaoMVP.md` §2 motivam um processo de aprovação, versionamento e critérios explícitos de aceite, mantendo o protocolo fixo e sem IA.

## What Changes

- Define revisão documentada da lista por psicólogo antes de sua ativação.
- Define versão imutável, histórico de alterações, autoria e aprovação da lista.
- Torna os metadados do revisor e do responsável pelo corpus configuráveis e auditáveis no gerenciamento do sistema, sem permitir aprovação automática.
- Define conjunto de avaliação revisado: falso positivo é aceitável; falso negativo no conjunto aprovado não é.
- Preserva resposta fixa com CVV 188 e SAMU 192, pausa de lembretes e alerta humano, sem IA.

## Out of Scope

- Criar ou sugerir termos, expressões, diagnósticos ou aconselhamento clínico.
- Alterar protocolo de resposta, números de emergência ou decisões de tratamento.
- Tratar a revisão como garantia de detecção de toda crise no mundo real.
- Incluir conversas, dados pessoais ou dados de saúde reais no corpus de teste.
- Modificar código ou documentos existentes nesta change.

## Capabilities

### New Capabilities
- `governanca-lista-crise`: revisão profissional, versionamento e gate de qualidade da lista de detecção de crise.
- A change `gerenciamento-configuracoes-operacionais` oferece os campos administrativos de revisor e responsável pelo corpus.

## Impact

- Gate de ativação de MC-10 e MC-11; requisitos operacionais descritos em `docs/planejamento/cards-motor-conversacao.md`.
- A revisão é limitada à governança e não altera as regras do protocolo fixo documentadas em `CLAUDE.md` e `openspec/config.yaml`.
