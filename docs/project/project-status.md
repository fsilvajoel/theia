# Estado do projeto

Última atualização: 2026-12-16 (noite) · Código auditado: `origin/main` em `2649c40`

## Em uma frase

A base de conversa está pronta e o CI da `main` voltou a passar, mas **o produto ainda não funciona de ponta a ponta**: não há lembrete, não há backup testado nem monitor, e não houve teste com WhatsApp real.

## Números (OpenSpec, verificados no código)

111 tarefas em 9 mudanças: **19 feitas, 17 parciais, 75 não feitas** (contagem feita em `77af55c`, antes dos PRs #3 e #4). Detalhe em [catalogo.md](catalogo.md).

## Escopo do MVP (decisões do Joel, 16/12)

- O MVP é **gratuito**: sem pagamento nem oferta paga nesta versão.
- **Fora do MVP:** oferta por Pix, "quebra isso" com IA, check-in de remédio e humor, relatório ao psicólogo e resumo pré-consulta, aliado familiar, resumo semanal, **protocolo de crise** (decisão do Joel, 16/12, à noite).
- Preview (simulado em 16/12, com serviços falsos): mostrável hoje o cadastro, os comandos, a captura por texto/áudio/encaminhada e a resposta numerada; com pouco trabalho, lembrete com Fiz/Adiar, check-in da manhã e resumo noturno. As demais funcionalidades ainda não foram classificadas.
- Consequência em aberto: sem cobrança, o critério de conversão (10%) precisa ser substituído.

## Funciona no código (testado, sem deploy)

Webhook → fila → worker, cadastro com consentimento, captura por texto/áudio/encaminhada, APAGAR/PAUSAR/VOLTAR/AJUDA, pergunta numerada (1/2/3).

## Na `main` (16/12)

- [PR #3](https://github.com/fsilvajoel/theia/pull/3) mesclado: corrige os 3 testes de crise desatualizados e prepara o Postgres da integração.
- [PR #4](https://github.com/fsilvajoel/theia/pull/4) mesclado: conserta a imagem Docker (ordem do `uv sync`, PATH), o `docker-compose.yml` (healthchecks, Evolution, `NUMERO_OPERADOR`) e o `.env.example`.
- CI da `main` verde após os dois merges (ruff, mypy, testes unitários e de integração).
- Build e compose foram testados localmente. Não há deploy, pareamento de WhatsApp nem envio real verificado.

## Bloqueadores do go-live (previsto para 17/12: não é viável como definido)

1. ~~`Dockerfile` quebrado~~ — corrigido no PR #4. Build local testado; sem deploy.
2. ~~`docker-compose.yml` quebrado~~ — corrigido no PR #4. Falta validar a Evolution em execução (pull da imagem, banco, cache e webhook).
3. ~~Compose não passa `NUMERO_OPERADOR`~~ — corrigido no PR #4. Falta confirmar que o alerta de crise chega ao operador (crise fora do MVP, ver acima).
4. **Lembrete de 3 toques não existe.** A captura agenda e o disparo é descartado.
5. ~~CI vermelho~~ — corrigido nos PRs #3 e #4; CI da `main` verde.
6. Sem backup, restauração testada ou monitor (adiado por decisão do Joel).
7. Teste real com WhatsApp (WAI-03) sem registro de execução.

## Em andamento

- Lembrete de 3 toques, check-in da manhã e resumo noturno: em branches locais, ainda fora da `main`.

## Riscos

- Lista de crise sem revisão de psicólogo; há falsos positivos ("vou morrer de rir") que também pausam a pessoa. Com a crise fora do MVP, esse risco sai do escopo do go-live, mas continua valendo para o que for ligado depois.
- Termo e regra de retenção de dados contraditórios entre documentos.
- WhatsApp não oficial: banimento derruba o piloto.

## Decisões pendentes (Joel)

1. Nova data do go-live.
2. Reter (com consentimento) ou apagar os dados após 22/01, e reescrever a regra em todos os documentos.
3. Cortar guildas, matriz de planos e portal desta fase.
4. Qual métrica de sucesso substitui a conversão, já que o MVP é gratuito.

Ver [parecer-2026-12-16.md](parecer-2026-12-16.md).

## Próxima ação

Integrar o lembrete de 3 toques; depois testar o pareamento do WhatsApp com número real e registrar a execução.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status.
- Decisões em `docs/adrs/`; especificações e tarefas em `openspec/`.
