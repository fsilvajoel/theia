# Handoff (17/12)

Estado completo em [project-status.md](project-status.md). Este arquivo é só a passagem.

## Contexto
A `main` está em `bbfd626`, com os PRs #6 (lembrete de 3 toques) e #7 (check-in da manhã) já mesclados. Protocolo de crise **fora desta entrega** (decisão do Joel, 16/12), e o status, o guia do PM, o `CLAUDE.md` e o `openspec/config.yaml` foram atualizados nesse sentido.

## Próximo passo
1. `openspec/changes/lembrete-tres-toques`: fechar teto de ritmo e recuperação de atrasos (tarefas 3.1 a 3.3). Sem a parte de crise da 4.1.
2. `openspec/changes/desafio-ano-novo-2027`: o que falta, sem planos e oferta.
3. `openspec/changes/flag-bateria-ativa`, depois da meta e do check-in.

WhatsApp pareado e testado localmente pelo Joel (informado em 17/12). Deploy adiado.

## Cuidados
- `tests/integracao/test_api.py` fixa a porta 5432, usada pelo Postgres do pilla nesta VM.
- `compose.dev.yml` é inválido (serviço `evolution` sem imagem).
- Os testes não foram rodados depois dos PRs #6 e #7: confirmar o CI da `main` antes de começar.
- Há worktrees marcadas como "prunable".

## Ler primeiro
`CLAUDE.md`, [project-status.md](project-status.md), [catalogo.md](catalogo.md), [parecer-2026-12-16.md](parecer-2026-12-16.md).

## Rodando (retomada 17/12 08:55)

| Feature | Tarefa | Branch | Como |
|---|---|---|---|
| lembrete | 3.1, 3.2, 3.3, 2.2, 4.2 | router/a-ritmo-correcao | subagente Sonnet (fallback de cota, pedido do Joel) |
| desafio | 5.1 | router/b-turma-fila-2 | subagente Sonnet |
| bateria | 2.1 | router/c-encerramento | subagente Sonnet |

**Desafio 5.1 falhou (17/12, lote b-onda1-4):** `make verificar` verde (804), revisor sem cota; revisão manual reprova: não há `inscricoes_turma`, contagens devolvem 0, ninguém é inscrito, só entra na fila. Código não commitado na worktree de router/b-turma-fila. Próxima ação: apagar essa worktree/branch e redespachar do zero com `.router/b-onda1-4.plano.md` (retomar em cima do parcial já falhou uma vez), quando houver cota. A 5.2 depende disso.

**Desafio 4.2 parcial (peso depois de salvo): sem cota (17/12 ~09:07).** Todos os modelos de construtor esgotados; nada foi escrito. Próxima ação: redespachar `.router/b-onda1-5.plano.md` quando a cota voltar.

**Lembrete 3.1: reparo parou por cota (17/12 ~09:10).** Restam 8 erros de ruff; código não commitado na worktree de router/a-ritmo-correcao. Próxima ação: `reparar.sh .router/a-ritmo-correcao.md` quando a cota voltar, commitar e mesclar.

## Histórico: parado por cota (integracao/mvp-features, 17/12 ~02:30)

Cota diária dos modelos grátis do OpenRouter esgotada às 02:30 (`free-models-per-day-high-balance`). Retomado às 08:55: o Joel informou 337 chamadas disponíveis.

| Tarefa | Onde está (não commitado, na worktree da branch) | Próxima ação |
|---|---|---|
| lembrete 3.1 | router/a-ritmo-correcao (sobre router/a-teto-ritmo, que tem defeito) | reparar.sh .router/a-ritmo-correcao.md (8 erros de ruff), commitar, mesclar |
| desafio 5.1 | router/b-turma-fila | redespachar .router/b-onda1-4.plano.md: ainda sem inscritos, contagens fixas em 0, posição na fila sem trava |

Restante da onda 1: lembrete 3.2, 3.3 (passar o relógio injetado à contagem da 3.1) e 4.2; desafio 5.2, 5.3 e peso depois de salvo (4.2); fechar com testes de integração (3.4) e head único do Alembic (0011 e 0013).
Ondas 2 e 3: não iniciadas.
Pulado por depender do Joel: desafio 2.1 e 10.1. A 2.4 depende do formato real do voto (2.1).
Planos e resultados em .router/ desta worktree (os da primeira rodada estão em ~/code/theia/.router/). Contexto7 indisponível.
