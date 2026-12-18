# Estado do projeto

Última atualização: 2026-12-18 · ondas 1 a 4 na `main`; onda 5 em `integracao/onda-5` (local)

## Em uma frase

Lembrete com teto de ritmo e recuperação, turmas com fila e limite diário e correção de peso estão na `main`, com testes unitários e de integração verdes; **nada está no ar**.

## Onde estamos

| Onda | Estado |
|---|---|
| 1 | Fechada em 17/12 (873 unitários e todos os de integração verdes) |
| 2 | Concluída em 17/12, com duas parciais (929 unitários e 126 de integração verdes) |
| 3 | Na `main` pelo [PR #11](https://github.com/fsilvajoel/theia/pull/11): card do dia 7 e envio (976 unitários e 128 de integração verdes) |
| 4 | Na `main` pelo [PR #12](https://github.com/fsilvajoel/theia/pull/12) (demonstração e guildas), com os ajustes dos [PRs #13](https://github.com/fsilvajoel/theia/pull/13) (slides e guia do PM), [#14](https://github.com/fsilvajoel/theia/pull/14) (título com maiúscula) e [#15](https://github.com/fsilvajoel/theia/pull/15) (resposta a emoji e "ok"). Envio real no WhatsApp testado em 17/12. O que entra e sai está no [handoff](handoff.md) |

| Feature | Feito | Falta |
|---|---|---|
| Lembrete de 3 toques | 8 de 9 | 4.1 (a parte de crise está fora do escopo) |
| Desafio de Ano Novo | 22 de 42 | 2.4 e 4.5 parciais; detalhe no [catálogo](catalogo.md) |
| Flag da bateria do dia | 1.1, 1.2, 2.1, 2.2, 3.1 | 2.3 parcial |

- Dependem do Joel: desafio 2.1 (voto real de enquete) e 10.1 (ensaio com 10 pessoas em tempo real), até 20/12; revisão da 1.2.
- Fora desta entrega no desafio: 3.5 (crise), a fase 2 das guildas (8), 9 (planos e oferta), 10.2 (métrica viral).
- Verificado em 18/12 (onda 5): downgrade das migrações do app até `0001_base` e novo upgrade, em banco temporário na porta 5433 (as do Procrastinate são irreversíveis e ficam fora).
- Onda 3 feita por subagentes Claude Sonnet: a cota grátis do OpenRouter esgotou em 17/12 (zera 00:00 UTC, 21h de Brasília).
- Foco atual (Joel, 17/12): material para apresentar a investidores. Guildas essenciais voltaram ao escopo (onda 4).

## Configurar antes de ligar

- `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` (1 a 120): sem ela, lembrete com mais de 5 minutos de atraso não é enviado.
- `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS` (31 ou mais): liga a redução de ritmo.
- `BATERIA_ENCERRAMENTO`: data de encerramento da fase.
- `CARDS_ATIVOS` (padrão `false`): liga o card do dia 7; exige também `fechamento_ativo`. Envio real de imagem pela Evolution testado em 17/12.
- `ENQUETE_ATIVA` e `ECO_ATIVO`: manter `false` até a validação do voto real (2.1). Só depois de validada, e com ok do Joel, entram na lista de ligar.

### Chaves ligadas em 02/01 (D7)

Ligar na virada, em produção, só estas (todas `false` por padrão no `.env.example`): `FECHAMENTO_ATIVO`, `CARDS_ATIVOS`, `CUTUCADA_ATIVA`, `GUILDAS_ATIVAS` e `BATERIA_ATIVA`, mais os valores que elas pedem: `NUMERO_TEHIA`, `URL_PUBLICA` e `BATERIA_ENCERRAMENTO` (D6: data após 22/01; o apagamento roda a partir dela). Manter `GUILDAS_BLOQUEIO_DIA8=true`.

Ficam desligadas: `ENQUETE_ATIVA` e `ECO_ATIVO` (D7) e `DEMO_ATIVA` (só para apresentação). `ROTEAMENTO_IA_ATIVO` não é citada na D7: fica `false` até o Joel decidir.

Roteiros para validar antes: [roteiro-validacao-d8.md](roteiro-validacao-d8.md) (voto real 2.1 e ensaio 10.1).

## Escopo desta entrega (decisões do Joel)

- O MVP é **gratuito**: sem pagamento nem oferta paga nesta versão.
- **Fora desta entrega:**
  - **Protocolo de crise** (decisão do Joel, 16/12). Não entra no go-live nem no beta. O código existente não é removido nem ampliado, e não há trabalho de lista, revisão ou alerta em andamento.
  - Oferta por Pix, "quebra isso" com IA, check-in de remédio e humor, relatório ao psicólogo e resumo pré-consulta, aliado familiar, resumo semanal.
  - Backup e monitor (adiados por decisão do Joel, 16/12).
- Preview (simulado em 16/12, com serviços falsos): mostrável hoje o cadastro, os comandos, a captura por texto/áudio/encaminhada e a resposta numerada.
- Consequência em aberto: sem cobrança, o critério de conversão (10%) precisa ser substituído.

## Funciona no código (testado, sem deploy)

- Webhook → fila → worker, cadastro com consentimento, captura por texto/áudio/encaminhada, APAGAR/PAUSAR/VOLTAR/AJUDA, pergunta numerada (1/2/3).
- Lembrete de 3 toques (Fiz / Adiar 15 min / Hoje não), sem IA (`modulos/lembretes/fluxos/lembrete.py`, migração `0010`).
- Check-in da manhã (`apps/worker/checkin.py`).
- Card do dia 7 (desafio 7.1 e 7.2, PR #11): gera a imagem 1080×1920 e envia com a cutucada e o link de convite, atrás de `CARDS_ATIVOS`. Migração `0020_cards`; head atual do app: `0022_cards_dia21`.

## Na `main`

- [PR #3](https://github.com/fsilvajoel/theia/pull/3): testes de crise atualizados e Postgres da integração (16/12).
- [PR #4](https://github.com/fsilvajoel/theia/pull/4): imagem Docker, compose e `.env.example` (16/12).
- [PR #5](https://github.com/fsilvajoel/theia/pull/5): status de 16/12 (16/12).
- [PR #6](https://github.com/fsilvajoel/theia/pull/6): lembrete de 3 toques (17/12).
- [PR #7](https://github.com/fsilvajoel/theia/pull/7): check-in da manhã e resumo (17/12).
- [PR #8](https://github.com/fsilvajoel/theia/pull/8): onda 1 (lembrete com teto e recuperação, turmas, correção de peso) (17/12).
- [PR #9](https://github.com/fsilvajoel/theia/pull/9): docs de status pós-PR #8 (17/12).
- [PR #10](https://github.com/fsilvajoel/theia/pull/10): onda 2 (17/12).
- [PR #11](https://github.com/fsilvajoel/theia/pull/11): onda 3, card do dia 7 (17/12).
- [PR #12](https://github.com/fsilvajoel/theia/pull/12): onda 4, demonstração e guildas (17/12). Sem o commit `df72d1d` (slides); recuperado no PR #13.
- [PR #13](https://github.com/fsilvajoel/theia/pull/13): slides da plataforma, guia do PM, mapa do desafio e decisões de 17/12.
- [PR #14](https://github.com/fsilvajoel/theia/pull/14): título da tarefa com primeira letra maiúscula (o teste de integração foi ajustado no mesmo PR; CI verde).
- [PR #15](https://github.com/fsilvajoel/theia/pull/15): emoji e "ok" solto recebem resposta, sem IA (CI verde).
- CI verde nos PRs #10 e #11.
- WhatsApp pareado e testado localmente (informado pelo Joel em 17/12; sem log ou roteiro no repositório).
- Sem deploy: adiado para o futuro por decisão do Joel.

## Bloqueadores do go-live

1. ~~`Dockerfile` quebrado~~: corrigido no PR #4. Build local testado; sem deploy.
2. ~~Teste local com WhatsApp (WAI-03)~~: feito pelo Joel (informado em 17/12).
3. Deploy no Coolify: adiado; a Evolution ainda não foi validada no servidor.
4. ~~Teto de ritmo e recuperação de lembretes atrasados~~: feitos (lembrete 3.1 a 3.3).
5. Métrica de sucesso sem definição (ver decisões pendentes).

## Decisões pendentes (Joel)

1. Nova data do go-live.
2. ~~Reter (com consentimento) ou apagar os dados após 22/01~~: **decidido (17/12): a bateria é apagada no fim da fase**, como manda o CLAUDE.md. O código já apagava (`CRON_APAGAR_BATERIA`); docs alinhados na onda 5.
3. ~~Cortar matriz de planos e portal desta fase~~: **decidido (17/12): fora desta entrega, sem cobrança** (guildas essenciais entraram na onda 4).
4. Qual métrica de sucesso substitui a conversão, já que o MVP é gratuito.
5. A `deploy-coolify-go-live` pede backup a cada 6 h e teste de restauração, mas o Joel adiou backup em 16/12. Manter o requisito no change ou tirar?

6. A vaga na turma é gravada no aceite do cadastro; a spec diz na primeira mensagem. Os usuários beta consomem vagas da turma 1 e a fila de espera não é promovida nem avisada.
7. O banco da Evolution guarda o texto original das mensagens encaminhadas. Aceitar ou limpar periodicamente?
8. Regras do lembrete a confirmar: ausência conta 30 min após o 3º toque (2 h após o 1º ou 2º); qualquer resposta, inclusive Adiar, conta como respondido; atraso de 5 min a 2 h envia "Foi mal, atrasei"; acima de 2 h expira, e o doc de deploy diz para passar ao próximo check-in.
9. Revisar os textos novos enviados ao usuário.

Ver [parecer-2026-12-16.md](parecer-2026-12-16.md).

## Decisões de 17/12

Detalhe e estado de cada item em [desafio-21-dias.md](desafio-21-dias.md), seção "Decisões do Joel (17/12)".

- D1. Meta diária escolhida pela pessoa (onda 5: comando META feito; pergunta no check-in e no dia 1 pendentes).
- D2. Resumo noturno com 3 linhas e pontos (feito na onda 5; textos novos pendentes de aprovação).
- D3. Meta diária substitui a pergunta das metas de 2027 no dia 1 (a fazer no código).
- D4. Sem cobrança: oferta do dia 14 fora desta entrega (decidido).
- D5. Card do dia 21 sai em 22/01, sem oferta (feito na onda 5; legenda pendente de aprovação).
- D6. Bateria apagada no fim da fase, após 22/01 (decidido; código já apagava, docs alinhados).
- D7. Chaves do desafio ligadas em 02/01, exceto ENQUETE_ATIVA e ECO_ATIVO (decidido).
- D8. Voto real (2.1) e ensaio com 10 pessoas (10.1, em tempo real): até 20/12 (decidido).
- D9. Domingo 03/01 sem ranking, pois as guildas abrem no dia 8 (decidido).

## Riscos

- WhatsApp não oficial: banimento derruba o piloto.
- Termo e regra de retenção de dados contraditórios entre documentos.
- Sem backup, uma falha do servidor perde os dados do piloto.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status.
- Decisões em `docs/adrs/`; especificações e tarefas em `openspec/`.
