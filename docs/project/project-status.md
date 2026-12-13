# Estado do projeto

## Visão geral

Projeto: Tehia — secretária digital no WhatsApp para adultos com TDAH no Brasil  
Última atualização: 2026-12-13  
Progresso geral: Não apurado. Os planos existentes não compartilham um denominador único; não estimar percentual sem consolidar as tarefas.

Objetivo: entregar o MVP da Tehia com segurança, continuidade entre sessões e critérios verificáveis. A stack e as regras de produto estão documentadas em `CLAUDE.md`, `openspec/config.yaml` e nos documentos de `docs/`.

## Funcionalidades

| Funcionalidade | Estado | Progresso |
|---|---|---|
| Testes manuais locais descritos em `docs/planejamento/testes-manuais-locais.md` | Concluído conforme registro de 2026-12-12 | Roteiros marcados como verificados; o documento registra 695 testes automatizados aprovados |
| Implementação e preparação do MVP/go-live | Em andamento; confirmar estado mais recente | Não apurado |
| Funcionalidades do Desafio de 21 dias | Planejadas/em andamento conforme OpenSpec | Não apurado |

## Foco atual

Tarefa: reconciliar os itens críticos do roadmap com as evidências mais recentes e confirmar seus estados atuais.  
Responsável: Joel e equipe, conforme responsáveis registrados nos planos.  
Estado: a confirmar; os documentos consultados foram atualizados em 2026-12-12.

## Concluído

- Registro de testes manuais locais ponta a ponta, incluindo cadastro, comandos, crise, exclusão, enquete e testes automatizados (conforme `docs/planejamento/testes-manuais-locais.md`).
- Camada inicial de Project Memory e instruções para continuidade de sessão.
- Correção da crise antes do cadastro: usuários `novo` ou `em_cadastro` não são mais pausados; o protocolo de crise continua respondendo e registrando alerta.
- Recuperação de pausas antigas sem consentimento: `VOLTAR` retorna o usuário a `em_cadastro`, não a `ativo`.

## Em andamento

- Preparação do MVP conforme planos e mudanças OpenSpec; consultar os arquivos de tarefas antes de atualizar o percentual ou declarar itens concluídos.

## Pendente

- Confirmar a disponibilidade das chaves OpenRouter e Groq necessárias aos testes de captura, conforme o mesmo documento.
- Atualizar este status a partir da situação verificada dos itens P0 e dependências de go-live em `docs/planejamento/proximos-10-itens.md`.

## Riscos

- O documento de testes manuais reporta que a crise antes do cadastro pode deixar a pessoa pausada e impedir o cadastro; a situação atual precisa ser confirmada.
- O estado dos planos e das dependências de go-live pode ter mudado depois da última atualização documentada.

## Bloqueadores

- Não há bloqueador operacional atual confirmado nesta consolidação. Os bloqueios reportados nos documentos de planejamento devem ser verificados com seus responsáveis.

## Próxima ação

- Validar com o responsável o estado do bug de crise pré-cadastro e das dependências P0; então atualizar o foco, os bloqueadores e os percentuais com evidência.

## Fonte de decisões

Decisões arquiteturais permanecem em `docs/adrs/`. Especificações e tarefas de mudanças ficam em `openspec/`; este arquivo consolida o estado geral, sem duplicar esses registros.

## Padrão de encerramento de cards

Cards de desenvolvimento só são considerados encerrados depois de commitados e mesclados na `main`. Em seguida, a worktree deve ser removida com segurança para liberar espaço, após confirmar que não há alterações pendentes. Este fluxo não remove a branch.
