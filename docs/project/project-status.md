# Estado do projeto

Ondas 1 a 7 na `main` (PRs #8 a #29). Não há lote de código em andamento. Próxima onda: **deploy no Coolify** (mudança `openspec/changes/deploy-coolify-go-live`), em configuração pelo Joel.

## Em uma frase

Todo o escopo de código do MVP gratuito está na `main`, com testes unitários verdes (1133, `make verificar` com exit 0). **Nada está no ar**: falta subir o Compose no Coolify, parear o WhatsApp no servidor, backup e restauração.

## Onde estamos

| Onda | Entrega | PR |
|---|---|---|
| 1 | Lembrete com teto e recuperação, turmas, correção de peso | [#8](https://github.com/fsilvajoel/theia/pull/8) |
| 2 | Fechar dia, resumo, convites, bateria (duas parciais) | [#10](https://github.com/fsilvajoel/theia/pull/10) |
| 3 | Card do dia 7 e envio real de imagem | [#11](https://github.com/fsilvajoel/theia/pull/11) |
| 4 | Demonstração e guildas, com ajustes | [#12](https://github.com/fsilvajoel/theia/pull/12), [#13](https://github.com/fsilvajoel/theia/pull/13), [#14](https://github.com/fsilvajoel/theia/pull/14), [#15](https://github.com/fsilvajoel/theia/pull/15) |
| 5 | Resumo de 3 linhas, card do dia 21, meta diária (comando META), revogar bateria | [#21](https://github.com/fsilvajoel/theia/pull/21) |
| 6 | Pergunta da meta no check-in e promoção da fila de espera | [#25](https://github.com/fsilvajoel/theia/pull/25) |
| 7 | Espaçamento dos envios em massa (`ESPACAMENTO_ENVIOS_SEGUNDOS`) | [#27](https://github.com/fsilvajoel/theia/pull/27) |

Complementos: PR #23 (datas removidas dos documentos), #24 (decisões da onda 6), #28 (status da onda 7), #29 (testes extras do card do dia 21).

**Verificação:** `make verificar` com 1133 unitários, exit 0. Integração: 3 falhas herdadas do banco de dev compartilhado (`test_lembrete_fiz`, `test_ligacao_worker`, `test_reminder_poll_and_number`), que também falham na base anterior. A integração ainda não rodou no CI com Postgres próprio. Postgres do theia na porta 5433.

## Pendências reais antes do lançamento

**Deploy (próxima onda).** Detalhe em `openspec/changes/deploy-coolify-go-live/tasks.md` (2 de 8 feitos: mapeamento do Compose e ausência de segredos).
- Subir o Compose no Coolify apontado à `main` e validar portas e redes.
- Parear o WhatsApp no servidor e confirmar que a Evolution aceita `AUTHENTICATION_API_KEY`.
- Backup do Postgres e teste de restauração. O Joel adiou o backup; o change ainda o exige (a 6 h). Decidir: manter ou tirar.
- Monitor externo e checklist de go-live. O heartbeat do worker ainda não existe no código (`HEARTBEAT_URL` é lida, mas nenhuma tarefa a chama).

**Código.**
- Aviso pelo canal quando alguém sai da fila de espera (a promoção já funciona).
- Meta diária no fim do onboarding (D3), no lugar das metas de 2027.
- Sugestão de atividades calibrada pela bateria.
- `docker-compose.yml` não repassa `ESPACAMENTO_ENVIOS_SEGUNDOS` aos serviços (vale o padrão 2); incluir se quiser ajustar pelo Coolify.

**Depende do Joel.**
- Voto real da enquete (desafio 2.1) e ensaio com 10 pessoas em tempo real (10.1), antes do congelamento.
- Revisão do `docs/etapa8_implementacaoMVP.md` (desafio 1.2).
- Decidir o que fazer com o telefone de teste que aparece em testes da `main` (repo público).

## Configurar antes de ligar

- `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` (1 a 120): sem ela, lembrete com mais de 5 minutos de atraso não é enviado.
- `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS` (31 ou mais): liga a redução de ritmo.
- `BATERIA_ENCERRAMENTO`: data de encerramento da fase; o apagamento da bateria roda a partir dela.
- `ESPACAMENTO_ENVIOS_SEGUNDOS` (padrão 2; 0 desliga): intervalo entre envios em massa.
- `CARDS_ATIVOS` (padrão `false`): liga os cards dos dias 7 e 21; exige também `FECHAMENTO_ATIVO`.
- `ENQUETE_ATIVA` e `ECO_ATIVO`: `false` até a validação do voto real (2.1).

### Chaves ligadas no dia 1 (D7)

Só estas (todas `false` por padrão no `.env.example`): `FECHAMENTO_ATIVO`, `CARDS_ATIVOS`, `CUTUCADA_ATIVA`, `GUILDAS_ATIVAS` e `BATERIA_ATIVA`, mais `NUMERO_TEHIA`, `URL_PUBLICA` e `BATERIA_ENCERRAMENTO`. Manter `GUILDAS_BLOQUEIO_DIA8=true`.

Ficam desligadas: `ENQUETE_ATIVA`, `ECO_ATIVO`, `ROTEAMENTO_IA_ATIVO` (decisão 7) e `DEMO_ATIVA` (só para apresentação).

Roteiros para validar antes: [roteiro-validacao-d8.md](roteiro-validacao-d8.md).

## Escopo desta entrega (decisões do Joel)

- O MVP é **gratuito**: sem pagamento nem oferta paga. Métrica de sucesso: voltar no 3º dia (decisão 5).
- **Fora desta entrega:** protocolo de crise (o código existente não é removido nem ampliado), oferta por Pix, "quebra isso" com IA, check-in de remédio e humor, relatório ao psicólogo, aliado familiar, resumo semanal, planos, métrica viral, fase 2 das guildas, painel de configurações, clarificação conversacional.
- Backup e monitor: adiados pelo Joel, mas entram no deploy (ver acima).
- Bateria apagada no fim da fase, após o Desafio (D6). Mensagem encaminhada: original guardado na Evolution por 30 dias, com limpeza diária (decisão 6).

## Funciona no código (testado, sem deploy)

- Webhook, fila e worker; cadastro com consentimento; captura por texto, áudio e encaminhada; APAGAR/PAUSAR/VOLTAR/AJUDA; pergunta numerada.
- Lembrete de 3 toques com teto de ritmo e recuperação de atrasos (`modulos/lembretes`).
- Check-in da manhã (`apps/worker/checkin.py`) com bateria e meta do dia.
- Pontos no "Fiz", meta diária, fechamento às 23h55, resumo noturno de 3 linhas, coringa e resgate.
- Turmas com limite diário, fila de espera e promoção; convites e cutucada; guildas e página de ranking.
- Cards dos dias 7 e 21 (1080x1920), com envio real testado. Head de migração do app: `0022_cards_dia21`.
- WhatsApp pareado e testado só localmente (informado pelo Joel).

## Decisões

Decisões de produto das ondas 5 a 7 (D1 a D9) em [desafio-21-dias.md](desafio-21-dias.md); decisões 1 a 9 da onda 6 em [decisoes-onda-6.md](decisoes-onda-6.md). Decisões técnicas em `docs/adrs/`.

## Riscos

- WhatsApp não oficial: banimento derruba o piloto.
- Sem backup testado, uma falha do servidor perde os dados do piloto.
- Servidor em casa: queda de luz ou internet derruba os lembretes (plano B em `docs/deploy_homeserver_coolify.md`).
- Envio em massa: mitigado pelo espaçamento da onda 7.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status.
- Decisões em `docs/adrs/`; especificações e tarefas em `openspec/`.
- Sem datas no projeto (decisão do Joel): usar ondas e ordem, não calendário.
