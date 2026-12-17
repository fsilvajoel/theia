# Estado do projeto

Última atualização: 2026-12-16 · Código auditado: `origin/main` em `77af55c`

## Em uma frase

A base de conversa está pronta, mas **o produto ainda não funciona de ponta a ponta**: não há lembrete, a imagem Docker não constrói e o CI está vermelho.

## Números (OpenSpec, verificados no código)

111 tarefas em 9 mudanças: **19 feitas, 17 parciais, 75 não feitas**. Detalhe em [catalogo.md](catalogo.md).

## Escopo do MVP (decisões do Joel, 16/12)

- O MVP é **gratuito**: sem pagamento nem oferta paga nesta versão.
- **Fora do MVP:** oferta por Pix, "quebra isso" com IA, check-in de remédio e humor, relatório ao psicólogo e resumo pré-consulta, aliado familiar, resumo semanal.
- Em análise: o que dá para mostrar ao cliente final como preview. As demais funcionalidades ainda não foram classificadas.
- Consequência em aberto: sem cobrança, o critério de conversão (10%) precisa ser substituído.

## Funciona no código (testado, sem deploy)

Webhook → fila → worker, cadastro com consentimento, captura por texto/áudio/encaminhada, crise, APAGAR/PAUSAR/VOLTAR/AJUDA, pergunta numerada (1/2/3).

## Bloqueadores do go-live (previsto para 17/12: não é viável como definido)

1. `Dockerfile`: `uv sync` roda antes de copiar `src/`; o build falha. Depois disso, `uvicorn`, `procrastinate` e `alembic` ficam fora do PATH.
2. `docker-compose.yml`: healthchecks quebrados; imagem da Evolution com pull negado; Evolution sem banco, cache e webhook configurados.
3. Compose não passa `NUMERO_OPERADOR` (alerta de crise não chega a ninguém) nem as flags.
4. **Lembrete de 3 toques não existe.** A captura agenda e o disparo é descartado.
5. CI vermelho: 3 testes de crise desatualizados desde `691f784`; mypy quebra em `apps/worker/tarefas.py:258`.
6. Sem backup, restauração testada ou monitor.
7. Teste real com WhatsApp (WAI-03) sem registro de execução.

## Riscos

- Lista de crise sem revisão de psicólogo; há falsos positivos ("vou morrer de rir") que também pausam a pessoa.
- Termo e regra de retenção de dados contraditórios entre documentos.
- WhatsApp não oficial: banimento derruba o piloto.

## Decisões pendentes (Joel)

1. Nova data do go-live.
2. Reter (com consentimento) ou apagar os dados após 22/01, e reescrever a regra em todos os documentos.
3. Manter a crise no MVP e quem faz a revisão.
4. Cortar guildas, matriz de planos e portal desta fase.
5. Qual métrica de sucesso substitui a conversão, já que o MVP é gratuito.

Ver [parecer-2026-12-16.md](parecer-2026-12-16.md).

## Próxima ação

Consertar build, compose e CI; depois implementar `lembrete-tres-toques`.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status.
- Decisões em `docs/adrs/`; especificações e tarefas em `openspec/`.
