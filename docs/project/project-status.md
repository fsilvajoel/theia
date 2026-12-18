# Estado do projeto

Ondas 1 a 7 na `main`; não há lote em andamento.

## Em uma frase

Lembrete com teto de ritmo e recuperação, turmas com fila e promoção, pergunta da meta no check-in, bateria, cards e guildas estão na `main`, com testes unitários verdes; **nada está no ar**.

## Onde estamos

| Onda | Estado |
|---|---|
| 1 | Fechada (873 unitários e todos os de integração verdes) |
| 2 | Concluída, com duas parciais (929 unitários e 126 de integração verdes) |
| 3 | Na `main` pelo [PR #11](https://github.com/fsilvajoel/theia/pull/11): card do dia 7 e envio (976 unitários e 128 de integração verdes) |
| 4 | Na `main` pelo [PR #12](https://github.com/fsilvajoel/theia/pull/12) (demonstração e guildas), com os ajustes dos [PRs #13](https://github.com/fsilvajoel/theia/pull/13), [#14](https://github.com/fsilvajoel/theia/pull/14) e [#15](https://github.com/fsilvajoel/theia/pull/15). Envio real no WhatsApp testado |
| 5 | Na `main` pelo [PR #21](https://github.com/fsilvajoel/theia/pull/21): resumo de 3 linhas, card do dia 21, meta diária (comando), revogar bateria |
| 6 | Na `main` pelo [PR #25](https://github.com/fsilvajoel/theia/pull/25): pergunta da meta no check-in e promoção da fila de espera. Decisões registradas pelo [PR #24](https://github.com/fsilvajoel/theia/pull/24) |
| 7 | Na `main` pelo [PR #27](https://github.com/fsilvajoel/theia/pull/27): espaçamento dos envios em massa (decisão 9). CI verde; 1126 unitários, exit 0 |

Verificação da onda 6 na integração: `make verificar` com 1119 testes unitários, exit 0. Testes de integração: 1249 passaram e 3 falharam (`test_lembrete_fiz`, `test_ligacao_worker`, `test_reminder_poll_and_number`). As mesmas 3 falham na base anterior, por estado do banco de dev compartilhado. Ainda não verificado no CI com Postgres próprio.

### Pendências por feature

- **Lembrete de 3 toques:** falta 4.1, a parte de crise, fora do escopo.
- **Desafio de Ano Novo:** pergunta da meta no check-in feita (onda 6); fila promove, mas o aviso da promoção pelo canal ainda não existe; meta no fim do onboarding (D3) e sugestão de atividades pela bateria pendentes. Contagem detalhada no [catálogo](catalogo.md).
- **Flag da bateria do dia:** 2.3 parcial.
- Dependem do Joel: desafio 2.1 (voto real de enquete) e 10.1 (ensaio com 10 pessoas em tempo real), antes do congelamento; revisão da 1.2.
- Fora desta entrega no desafio: 3.5 (crise), a fase 2 das guildas (8), 9 (planos e oferta), 10.2 (métrica viral).
- Onda 3 feita por subagentes Claude Sonnet: a cota grátis do OpenRouter esgotou (zera 00:00 UTC, 21h de Brasília).
- Foco atual (Joel): material para apresentar a investidores.

## Configurar antes de ligar

- `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` (1 a 120): sem ela, lembrete com mais de 5 minutos de atraso não é enviado.
- `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS` (31 ou mais): liga a redução de ritmo.
- `BATERIA_ENCERRAMENTO`: data de encerramento da fase.
- `CARDS_ATIVOS` (padrão `false`): liga o card do dia 7; exige também `fechamento_ativo`. Envio real de imagem pela Evolution testado.
- `ENQUETE_ATIVA` e `ECO_ATIVO`: manter `false` até a validação do voto real (2.1). Só depois de validada, e com ok do Joel, entram na lista de ligar.
- `ESPACAMENTO_ENVIOS_SEGUNDOS` (padrão 2; 0 desliga): intervalo entre envios em massa. Entra com a onda 7.

### Chaves ligadas no dia 1 (D7)

Ligar na virada, em produção, só estas (todas `false` por padrão no `.env.example`): `FECHAMENTO_ATIVO`, `CARDS_ATIVOS`, `CUTUCADA_ATIVA`, `GUILDAS_ATIVAS` e `BATERIA_ATIVA`, mais os valores que elas pedem: `NUMERO_TEHIA`, `URL_PUBLICA` e `BATERIA_ENCERRAMENTO` (D6: data após o Desafio; o apagamento roda a partir dela). Manter `GUILDAS_BLOQUEIO_DIA8=true`.

Ficam desligadas: `ENQUETE_ATIVA` e `ECO_ATIVO` (D7) e `DEMO_ATIVA` (só para apresentação). `ROTEAMENTO_IA_ATIVO` não é citada na D7: fica `false` até o Joel decidir.

Roteiros para validar antes: [roteiro-validacao-d8.md](roteiro-validacao-d8.md) (voto real 2.1 e ensaio 10.1).

## Escopo desta entrega (decisões do Joel)

- O MVP é **gratuito**: sem pagamento nem oferta paga nesta versão.
- **Fora desta entrega:**
  - **Protocolo de crise** (decisão do Joel). Não entra no go-live nem no beta. O código existente não é removido nem ampliado, e não há trabalho de lista, revisão ou alerta em andamento.
  - Oferta por Pix, "quebra isso" com IA, check-in de remédio e humor, relatório ao psicólogo e resumo pré-consulta, aliado familiar, resumo semanal.
  - Backup e monitor (adiados por decisão do Joel).
- Preview (simulado, com serviços falsos): mostrável hoje o cadastro, os comandos, a captura por texto/áudio/encaminhada e a resposta numerada.
- Consequência em aberto: sem cobrança, o critério de conversão precisa ser substituído. A decisão 5 troca a conversão por voltar no 3º dia.

## Funciona no código (testado, sem deploy)

- Webhook → fila → worker, cadastro com consentimento, captura por texto/áudio/encaminhada, APAGAR/PAUSAR/VOLTAR/AJUDA, pergunta numerada (1/2/3).
- Lembrete de 3 toques (Fiz / Adiar 15 min / Hoje não), sem IA (`modulos/lembretes/fluxos/lembrete.py`, migração `0010`).
- Check-in da manhã (`apps/worker/checkin.py`), com pergunta da bateria e da meta do dia.
- Fila de espera: quem chega com a turma lotada entra na fila; o primeiro da fila é promovido quando abre vaga (`modulos/turmas`). Aviso pelo canal ainda não.
- Card do dia 7 (desafio 7.1 e 7.2, PR #11): gera a imagem 1080×1920 e envia com a cutucada e o link de convite, atrás de `CARDS_ATIVOS`. Migração `0020_cards`; head atual do app: `0022_cards_dia21`.

## Na `main`

- [PR #3](https://github.com/fsilvajoel/theia/pull/3): testes de crise atualizados e Postgres da integração.
- [PR #4](https://github.com/fsilvajoel/theia/pull/4): imagem Docker, compose e `.env.example`.
- [PR #5](https://github.com/fsilvajoel/theia/pull/5): status.
- [PR #6](https://github.com/fsilvajoel/theia/pull/6): lembrete de 3 toques.
- [PR #7](https://github.com/fsilvajoel/theia/pull/7): check-in da manhã e resumo.
- [PR #8](https://github.com/fsilvajoel/theia/pull/8): onda 1 (lembrete com teto e recuperação, turmas, correção de peso).
- [PR #9](https://github.com/fsilvajoel/theia/pull/9): docs de status pós-PR #8.
- [PR #10](https://github.com/fsilvajoel/theia/pull/10): onda 2.
- [PR #11](https://github.com/fsilvajoel/theia/pull/11): onda 3, card do dia 7.
- [PR #12](https://github.com/fsilvajoel/theia/pull/12): onda 4, demonstração e guildas. Sem o commit `df72d1d` (slides); recuperado no PR #13.
- [PR #13](https://github.com/fsilvajoel/theia/pull/13): slides da plataforma, guia do PM, mapa do desafio e decisões do Joel.
- [PR #14](https://github.com/fsilvajoel/theia/pull/14): título da tarefa com primeira letra maiúscula.
- [PR #15](https://github.com/fsilvajoel/theia/pull/15): emoji e "ok" solto recebem resposta, sem IA.
- [PR #21](https://github.com/fsilvajoel/theia/pull/21): onda 5 (resumo de 3 linhas, card do dia 21, meta diária, revogar bateria).
- [PR #23](https://github.com/fsilvajoel/theia/pull/23): remoção de datas do cronograma e dos títulos, foco no MVP.
- [PR #24](https://github.com/fsilvajoel/theia/pull/24): sincroniza decisões da onda 6 e textos aprovados.
- [PR #25](https://github.com/fsilvajoel/theia/pull/25): onda 6 (pergunta da meta no check-in e promoção da fila de espera).
- WhatsApp pareado e testado localmente (informado pelo Joel; sem log ou roteiro no repositório).
- Sem deploy: adiado para o futuro por decisão do Joel.

## Bloqueadores do go-live

1. ~~`Dockerfile` quebrado~~: corrigido no PR #4. Build local testado; sem deploy.
2. ~~Teste local com WhatsApp (WAI-03)~~: feito pelo Joel (informado).
3. Deploy no Coolify: adiado; a Evolution ainda não foi validada no servidor.
4. ~~Teto de ritmo e recuperação de lembretes atrasados~~: feitos (lembrete 3.1 a 3.3).
5. Métrica de sucesso sem definição (ver decisões pendentes).

## Decisões pendentes (Joel)

1. Nova data do go-live.
2. ~~Reter (com consentimento) ou apagar os dados após o Desafio~~: **decidido: a bateria é apagada no fim da fase**, como manda o CLAUDE.md. O código já apagava (`CRON_APAGAR_BATERIA`); docs alinhados na onda 5.
3. ~~Cortar matriz de planos e portal desta fase~~: **decidido: fora desta entrega, sem cobrança** (guildas essenciais entraram na onda 4).
4. Qual métrica de sucesso substitui a conversão, já que o MVP é gratuito. (Decisão 5 do lote: voltar no 3º dia.)
5. A `deploy-coolify-go-live` pede backup a cada 6 h e teste de restauração, mas o Joel adiou backup. Manter o requisito no change ou tirar?
6. ~~Fila de espera: vaga gravada no aceite e promoção automática~~: **decidido e implementado (onda 6)**. Falta só o aviso pelo canal à pessoa promovida.
7. O banco da Evolution guarda o texto original das mensagens encaminhadas. Aceitar ou limpar periodicamente? (Decisão 6: 30 dias, limpeza diária.)
8. Regras do lembrete a confirmar: ausência conta 30 min após o 3º toque; atraso de 5 min a 2 h envia "Foi mal, atrasei"; acima de 2 h expira sem envio.
9. Revisar os textos novos enviados ao usuário.
10. Cards em `cards-dia21` e `cards-dia21b` (33 arquivos não commitados, fora da main): commitar em branch para preservar ou descartar com ok explícito.
11. Voto real da enquete (2.1) e ensaio com 10 pessoas (10.1): dependem do Joel.

Ver [parecer-2026-12-16.md](parecer-2026-12-16.md).

## Decisões do Joel

Detalhe e estado de cada item em [desafio-21-dias.md](desafio-21-dias.md), seção "Decisões do Joel". Registro da onda 6 em [decisoes-onda-6.md](decisoes-onda-6.md).

- D1. Meta diária escolhida pela pessoa: comando META e pergunta no check-in feitos (onda 6); pergunta no dia 1 pendente.
- D2. Resumo noturno com 3 linhas e pontos (feito na onda 5; textos novos pendentes de aprovação).
- D3. Meta diária substitui a pergunta das metas de 2027 no dia 1 (a fazer no código).
- D4. Sem cobrança: oferta do dia 14 fora desta entrega (decidido).
- D5. Card do dia 21 sai no dia 21 do Desafio, sem oferta (feito na onda 5; legenda pendente de aprovação).
- D6. Bateria apagada no fim da fase, após o Desafio (decidido; código já apagava, docs alinhados).
- D7. Chaves do desafio ligadas no dia 1, exceto ENQUETE_ATIVA e ECO_ATIVO (decidido).
- D8. Voto real (2.1) e ensaio com 10 pessoas (10.1, em tempo real): antes do congelamento (decidido).
- D9. Domingo (dia 2) sem ranking, pois as guildas abrem no dia 8 (decidido).

## Riscos

- WhatsApp não oficial: banimento derruba o piloto.
- Termo e regra de retenção de dados contraditórios entre documentos.
- Sem backup, uma falha do servidor perde os dados do piloto.
- Envios em massa sem espaçamento podem disparar o bloqueio do WhatsApp; a onda 7 trata disso.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status.
- Decisões em `docs/adrs/`; especificações e tarefas em `openspec/`.
- Sem datas no projeto (decisão do Joel): usar ondas e ordem, não calendário.
