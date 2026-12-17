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

## Tarefas rodando (integracao/mvp-features)

| Feature | Tarefa | Branch | Lote |
|---|---|---|---|
| lembrete-tres-toques | 1.1, 1.2 (testes) | router/a-validacao-respostas | a-onda1-1 |
| desafio-ano-novo-2027 | 3.4 | router/b-retencao-encaminhada | b-onda1-1 |
| desafio-ano-novo-2027 | 4.7 | router/b-resgate-ligacao | b-onda1-1 |
| flag-bateria-ativa | 1.1, 2.1 | router/c-flag-bateria | c-onda1-1 |

Pulado por depender do Joel: desafio 2.1 e 10.1. A 2.4 depende do formato real do voto (2.1): envio, fallback numérico e voto simulado já existem e têm teste; fica sem marcar.
Contexto7 indisponível neste lote.
