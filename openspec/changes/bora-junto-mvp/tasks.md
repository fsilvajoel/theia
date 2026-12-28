# Tasks

Tarefas dos dois planos (`docs/superpowers/plans/2026-12-27-bora-junto-1-conta-web.md` e `...-2-desafio.md`) (já executados; ver o histórico do git). Uma tarefa por commit; cada uma termina com `make verificar` verde (e `pnpm lint && pnpm typecheck && pnpm test && pnpm build` nas do portal). Testes de lógica de backend: `uv run pytest <arquivo>`; integração usa o Postgres da porta 5460. Sem teste de componente nesta fase.

## 1. Plano 1: conta na web

- [x] 1.1 Base única e especificação: integrar `fix/meta-sim-e-digitos` e `fix/concluir-sem-horario`, subir o banco de teste na 5460, validar esta mudança OpenSpec, escrever a ADR 0029 e atualizar `CLAUDE.md` e `openspec/config.yaml`. Verificar: suíte verde com as duas correções juntas.
- [x] 1.2 Conta sem telefone: `Usuario.telefone` aceita nulo, migração `0025_contas_web` com `acessos`, `links_entrada` e `sessoes_web`, worker e demo filtrando conta sem telefone. Verificar: `tests/integracao/usuarios/test_conta_sem_telefone.py`, `alembic downgrade 0024_muse` e `upgrade heads`.
- [x] 1.3 Link de entrada e sessão: domínio de e-mail e caminhos aceitos, repositório e serviço com consumo atômico, settings `WEB_*` e `SMTP_*`, adaptador SMTP com limite de 10 s, Mailpit só em `127.0.0.1` no Compose de desenvolvimento, `ApagadorContasSQL` no apagador. Verificar: testes de domínio, configuração, SMTP e integração de acesso.
- [x] 1.4 API de entrada, cadastro e conta: cookie `__Host-tehia`, checagem de `Origin` e `Content-Type`, `Cache-Control: no-store`, limites `muitas_tentativas`, rotas de entrar, confirmar, cadastro, sessão e conta, e-mail em `BackgroundTask`. Verificar: testes das rotas com `WEB_ATIVA` ligada e desligada.
- [x] 1.5 Tarefas privadas e dias ativos: `SqlActiveDays` sobre `pontos_eventos`, conclusão comum a Muse e web em `apps/api/conclusao.py`, rotas de tarefa com toque duplo tratado. Verificar: testes unitários e de integração de conclusão.
- [x] 1.6 Cliente da API no portal: repasse `/api/:path*` no `next.config.ts` com `output: "standalone"`, job `portal` no `verificar.yml`. Verificar: lint, typecheck, test e build em `portal/`.
- [x] 1.7 Telas de entrada, Início, Meu espaço e Conta: `sessao.ts` com `destinationFor` e volta à tela, telas para 360 px, atualização otimista, termo atualizado. Verificar: testes de `sessao.ts`, roteiro no navegador com API, banco 5460 e Mailpit.

## 2. Plano 2: desafio

- [x] 2.1 Regras do desafio: `modulos/desafios` com regras de ponto, dia ativo, placar, meta e token HMAC. Verificar: `tests/unit/desafios`.
- [x] 2.2 Banco e dia ativo unificado: migração `0026_desafios`, repositório, consulta de dia ativo que responde só sim ou não, feed limitado a 30 marcações sem horário. Verificar: `tests/integracao/desafios` com Postgres real.
- [x] 2.3 Casos de uso: criar, repetir, convidar, entrar, marcar, reagir e sair, com travas na ordem pessoa e depois desafio. Verificar: testes de casos de uso e `make verificar`.
- [x] 2.4 API do desafio e prova de privacidade: rotas com `OriginLimiter` (30 por IP e 600 no total a cada 15 minutos), `Referrer-Policy: no-referrer` na página de convite, eventos sem conteúdo, `test_privacy.py`. A prova de privacidade cobre a web; WhatsApp e Muse ficam para a entrega 4. Verificar: `tests/contrato` e o teste de privacidade.
- [x] 2.5 Telas do desafio: `textos.ts`, `atualizacao.ts` (15 s, pausa com aba oculta), criar, convite, desafio, placar, feed e reações. Verificar: testes da lógica e roteiro no navegador em 360 px com quatro contas.
- [ ] 2.6 Operar o teste: comando `liberar` idempotente, comando `resumo` que imprime só contagens, imagem do portal em modo standalone com usuário sem privilégio, serviço `portal` nos Compose, `DESAFIOS_ATIVOS` e guia de operação. Verificar: testes do comando, `docker compose config -q` e roteiro nos contêineres locais.
