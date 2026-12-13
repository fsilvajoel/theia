# Handoff da sessão

## Contexto atual

O estado persistente da Tehia está em `docs/project/project-status.md`. O repositório já usa OpenSpec para especificações e tarefas, e `docs/adrs/` para decisões arquiteturais. Não duplique esses registros.

Os documentos de planejamento consultados são de 2026-12-12. O relatório de testes manuais descreve 695 testes automatizados aprovados e registra um possível bug grave de crise antes do cadastro; confirme o estado atual antes de tratar esse bug ou os itens de go-live como abertos ou resolvidos.

## Concluído nesta sessão

- Criada a estrutura Project Memory e a skill `session-steward`.
- Atualizado `CLAUDE.md` para apontar ao estado central e manter regras de persistência.
- Atualizado `openspec/config.yaml` com critérios explícitos de objetivo, aceite e status.
- Padronizado que cards de desenvolvimento terminam em commit e merge na `main`, seguidos pela remoção segura da worktree; a branch é preservada.

## Em andamento

- Avanço dos P0 do roadmap; iniciar pela correção da crise ficou concluída nesta sessão.

## Próximo passo

1. Leia `docs/project/project-status.md`.
2. Avançar o próximo P0 do caminho crítico em `docs/planejamento/proximos-10-itens.md`; o próximo item sem dependência externa confirmada é MC-22 (fila de produção).
3. Confirmar antes da implementação se a ligação dos adaptadores reais já alterou `src/tehia/adaptadores/procrastinate/fila.py`.
4. Atualizar o status e este handoff após commit/merge da próxima worktree.

## Decisões importantes

- O estado geral do projeto tem uma fonte central: `docs/project/project-status.md`.
- Cards de desenvolvimento só terminam após commit/merge verificados e remoção segura da worktree, sem apagar a branch.
- Decisões arquiteturais continuam registradas em `docs/adrs/`.
- OpenSpec continua sendo o fluxo SDD; não criar uma segunda árvore de specs.
- Não calcular progresso geral sem tarefas e denominador consolidados.

## Arquivos para ler primeiro

- `CLAUDE.md`
- `docs/project/project-status.md`
- `docs/planejamento/testes-manuais-locais.md`
- `docs/planejamento/proximos-10-itens.md`
- `openspec/config.yaml`
